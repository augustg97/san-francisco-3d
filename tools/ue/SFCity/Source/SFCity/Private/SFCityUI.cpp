#include "SFCityUI.h"
#include "SFPageMac.h"
#include "HAL/IConsoleManager.h"
#include "EngineUtils.h"
#include "Dom/JsonObject.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformProcess.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialParameterCollection.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SWebBrowser.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Widgets/Layout/SBox.h"

DEFINE_LOG_CATEGORY_STATIC(LogSFCity, Log, All);
ASFCityUI::ASFCityUI() { PrimaryActorTick.bCanEverTick = true; }

void ASFCityUI::BeginPlay()
{
	Super::BeginPlay();
	FParse::Value(FCommandLine::Get(), TEXT("SFPage="), Page);
	if (!CityLayers) CityLayers = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/SF/City/Layers/MPC_Layers.MPC_Layers"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	UGameViewportClient* View = GetWorld()->GetGameViewport(); if (!View || FParse::Param(FCommandLine::Get(), TEXT("NoSFPage"))) return;
	SAssignNew(Web, SWebBrowser).InitialURL(Page).ShowControls(false).ShowAddressBar(false).ShowErrorMessage(false).SupportsTransparency(true).BackgroundColor(FColor(0, 0, 0, 0)).BrowserFrameRate(60)
		.OnConsoleMessage(FOnConsoleMessageDelegate::CreateUObject(this, &ASFCityUI::Heard))
		.OnBeforePopup_Lambda([](FString Url, FString) { if (Url.StartsWith(TEXT("https://"))) FPlatformProcess::LaunchURL(*Url, nullptr, nullptr); return true; });
	Bridge = NewObject<USFBridge>(this); Bridge->To = this; Web->BindUObject(TEXT("sf"), Bridge, true);
	Root = SNew(SBox)[Web.ToSharedRef()]; View->AddViewportWidgetContent(Root.ToSharedRef(), 20);
	UE_LOG(LogSFCity, Log, TEXT("page layer on: %s"), *Page); Mode(true);
}

void ASFCityUI::EndPlay(const EEndPlayReason::Type Why)
{
	if (Root && GetWorld() && GetWorld()->GetGameViewport()) GetWorld()->GetGameViewport()->RemoveViewportWidgetContent(Root.ToSharedRef());
	Web.Reset(); Root.Reset(); Super::EndPlay(Why);
}

void ASFCityUI::Say(const FString& Js) { if (Web && bReady) Web->ExecuteJavascript(Js); }

void ASFCityUI::Mode(bool bWalking)
{
	bWalk = bWalking; APlayerController* PC = GetWorld()->GetFirstPlayerController(); if (!PC || !Web) return;
	const bool bTest = FParse::Param(FCommandLine::Get(), TEXT("SFTest")); // a test window leaves the mouse of the Mac alone
	if (bTest && bWalk) { Root->SetVisibility(EVisibility::HitTestInvisible); FInputModeGameAndUI M; M.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock); PC->SetInputMode(M); }
	else if (bWalk) { Root->SetVisibility(EVisibility::HitTestInvisible); PC->SetInputMode(FInputModeGameOnly()); PC->SetShowMouseCursor(false); }
	else { Root->SetVisibility(EVisibility::Visible); FInputModeUIOnly M; M.SetWidgetToFocus(Web); M.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock); PC->FlushPressedKeys(); PC->SetInputMode(M); PC->SetShowMouseCursor(true); }
	FSFPageMac::Dress(Page, bWalk);
	Say(bWalk ? TEXT("sf.mode('walk')") : TEXT("sf.mode('point')"));
}

bool ASFCityUI::Ray(const FVector& From, const FVector& Dir, FHitResult& Hit) const
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(SFLook), true); if (const APlayerController* PC = GetWorld()->GetFirstPlayerController()) Q.AddIgnoredActor(PC->GetPawn());
	return GetWorld()->LineTraceSingleByChannel(Hit, From, From + Dir * 60000., ECC_Visibility, Q);
}

FString ASFCityUI::Args(const FHitResult& H) { return FString::Printf(TEXT("%.0f,%.0f,%.0f,%.3f,%.3f"), H.ImpactPoint.X, H.ImpactPoint.Y, H.ImpactPoint.Z, H.ImpactNormal.X, H.ImpactNormal.Y); }
void ASFCityUI::Open(const FHitResult& H) { UE_LOG(LogSFCity, Verbose, TEXT("click on %s at %s"), *GetNameSafe(H.GetActor()), *H.ImpactPoint.ToString()); Say(FString::Printf(TEXT("sf.hit(%s)"), *Args(H))); }

void ASFCityUI::Tick(float Dt)
{
	Super::Tick(Dt); APlayerController* PC = GetWorld()->GetFirstPlayerController(); if (!PC || !bReady) return;
	FVector P; FRotator R; PC->GetPlayerViewPoint(P, R);
	if ((CamT += Dt) > .033f) { CamT = 0; if (!P.Equals(LastP, 2.) || FMath::Abs(R.Yaw - LastYaw) > .1) { LastP = P; LastYaw = R.Yaw; Say(FString::Printf(TEXT("sf.cam(%.0f,%.0f,%.0f,%.2f)"), P.X, P.Y, P.Z, R.Yaw)); } }
	if (!bWalk) return;
	FHitResult H;
	if ((LookT += Dt) > .15f) { LookT = 0; const FString A = Ray(P, R.Vector(), H) && H.Distance < 12000. ? Args(H) : FString(); if (A != LastLook) { LastLook = A; Say(FString::Printf(TEXT("sf.look(%s)"), *A)); } }
	if (PC->WasInputKeyJustPressed(EKeys::LeftMouseButton) && Ray(P, R.Vector(), H)) { Open(H); Mode(false); }
	else if (PC->WasInputKeyJustPressed(EKeys::Tab)) Mode(false);
	else if (PC->WasInputKeyJustPressed(EKeys::F)) { Mode(false); Say(TEXT("sf.find()")); }
}

void USFBridge::Say(const FString& Json) { if (ASFCityUI* A = To.Get()) { A->bBridge = true; A->Take(Json); } }
void ASFCityUI::Heard(const FString& Message, const FString&, int32, EWebBrowserConsoleLogSeverity) { if (!bBridge && Message.StartsWith(TEXT("SF {"))) Take(Message.Mid(3)); }

void ASFCityUI::Take(const FString& Json)
{
	UE_LOG(LogSFCity, Verbose, TEXT("page: %s"), *Json.Left(160));
	TSharedPtr<FJsonObject> J; if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), J) || !J) return;
	APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr; if (!PC) return;
	const TArray<TSharedPtr<FJsonValue>>* A; double N; FString S; UWorld* W = GetWorld();
	if (J->HasField(TEXT("ready"))) { bReady = true; LastP = FVector(1e9); Mode(bWalk); }
	if (J->TryGetArrayField(TEXT("go"), A) && A->Num() == 3)
	{
		// the page knows the ground to a few centimetres; the street in Unreal has the last word
		FVector To((*A)[0]->AsNumber(), (*A)[1]->AsNumber(), (*A)[2]->AsNumber()); FHitResult H; FCollisionQueryParams Q(SCENE_QUERY_STAT(SFGo), true); APawn* Me = PC->GetPawn(); Q.AddIgnoredActor(Me);
		if (W->LineTraceSingleByChannel(H, To + FVector(0, 0, 250), To - FVector(0, 0, 600), ECC_Visibility, Q) || W->LineTraceSingleByChannel(H, To + FVector(0, 0, 15000), To - FVector(0, 0, 15000), ECC_Visibility, Q)) To.Z = H.ImpactPoint.Z;
		else { UE_LOG(LogSFCity, Warning, TEXT("no ground at %s"), *To.ToString()); return; }
		if (Me) Me->SetActorLocation(To + FVector(0, 0, Me->GetSimpleCollisionHalfHeight() + 5), false, nullptr, ETeleportType::TeleportPhysics);
	}
	if (J->TryGetNumberField(TEXT("yaw"), N)) { FRotator R = PC->GetControlRotation(); R.Yaw = N; double T; if (J->TryGetNumberField(TEXT("pitch"), T)) R.Pitch = T; PC->SetControlRotation(R); }
	if (J->TryGetArrayField(TEXT("drag"), A) && A->Num() == 2) { FRotator R = PC->GetControlRotation().GetNormalized(); R.Yaw -= (*A)[0]->AsNumber() * .12; R.Pitch = FMath::Clamp(R.Pitch + (*A)[1]->AsNumber() * .12, -80., 80.); PC->SetControlRotation(R); }
	if (J->TryGetArrayField(TEXT("click"), A) && A->Num() == 2)
	{
		int32 X, Y; PC->GetViewportSize(X, Y); FVector O, D; FHitResult H;
		if (PC->DeprojectScreenPositionToWorld((*A)[0]->AsNumber() * X, (*A)[1]->AsNumber() * Y, O, D) && Ray(O, D, H)) Open(H);
	}
	if (J->HasField(TEXT("walk"))) Mode(true);
	if (CityLayers && J->TryGetNumberField(TEXT("sel"), N)) UKismetMaterialLibrary::SetScalarParameterValue(W, CityLayers, TEXT("Sel"), N + 1);
	if (CityLayers && J->TryGetStringField(TEXT("lens"), S)) UKismetMaterialLibrary::SetScalarParameterValue(W, CityLayers, TEXT("Lens"), S == TEXT("design") ? 1 : S == TEXT("money") ? 2 : S == TEXT("city") ? 3 : 0);
	if (J->TryGetStringField(TEXT("time"), S) && S != Time) { Time = S; OnTime.Broadcast(S); }
	if (J->TryGetStringField(TEXT("open"), S) && S.StartsWith(TEXT("https://"))) FPlatformProcess::LaunchURL(*S, nullptr, nullptr);
}

void USFCityStart::OnWorldBeginPlay(UWorld& W)
{
	Super::OnWorldBeginPlay(W); if (W.IsGameWorld() && FParse::Param(FCommandLine::Get(), TEXT("SFInfo"))) W.SpawnActor<ASFCityUI>();
}

static FAutoConsoleCommandWithWorldAndArgs SFPagePicture(TEXT("SF.PagePicture"), TEXT("SF.PagePicture file.png: the page alone, with its clear background"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W) { if (A.Num() && W) for (TActorIterator<ASFCityUI> I(W); I; ++I) FSFPageMac::Picture(I->Page, FString::Join(A, TEXT(" "))); }));
static FAutoConsoleCommandWithWorldAndArgs SFType(TEXT("SF.Type"), TEXT("SF.Type words: key presses for the window of this game, for testing"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& A, UWorld* W) { if (A.Num() && W) for (TActorIterator<ASFCityUI> I(W); I; ++I) FSFPageMac::Type(I->Page, FString::Join(A, TEXT(" "))); }));
