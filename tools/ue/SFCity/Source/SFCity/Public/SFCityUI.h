#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Subsystems/WorldSubsystem.h"
#include "SFCityUI.generated.h"

class ASFCityUI; class SWebBrowser; class SWidget; class UMaterialParameterCollection; enum class EWebBrowserConsoleLogSeverity;
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FSFTime, FString, Time);

/** What the page knows as window.ue.sf: the way its messages come in. Console lines do not reach the game in 5.9 on a Mac. */
UCLASS()
class USFBridge : public UObject
{
	GENERATED_BODY()
public:
	UFUNCTION() void Say(const FString& Json);
	TWeakObjectPtr<ASFCityUI> To;
};

/** One of these stands in the map. It lays the page (index.html?ui) over the picture as a clear layer and passes messages both ways; the page's half is site/ue.js. */
UCLASS()
class SFCITY_API ASFCityUI : public AActor
{
	GENERATED_BODY()
public:
	ASFCityUI();
	/** Where the page is served. -SFPage=http://... on the command line wins. */
	UPROPERTY(EditAnywhere, Category = "SF") FString Page = TEXT("http://127.0.0.1:7711/index.html?ui=1");
	/** Holds the numbers Lens (0 none, 1 design, 2 money, 3 city) and Sel (the chosen building + 1, or 0) for the post-process material. */
	UPROPERTY(EditAnywhere, Category = "SF") TObjectPtr<UMaterialParameterCollection> CityLayers;
	/** day, evening or night, when the button in the page is pressed */
	UPROPERTY(BlueprintAssignable, Category = "SF") FSFTime OnTime;
	UPROPERTY(BlueprintReadOnly, Category = "SF") FString Time = TEXT("day");

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Why) override;
	virtual void Tick(float Dt) override;

private:
	friend class USFBridge; void Say(const FString& Js); void Take(const FString& Json);
	UPROPERTY(Transient) TObjectPtr<USFBridge> Bridge; bool bBridge = false;
	void Heard(const FString& Message, const FString& Source, int32 Line, EWebBrowserConsoleLogSeverity Severity);
	void Mode(bool bWalking);
	bool Ray(const FVector& From, const FVector& Dir, FHitResult& Hit) const;
	void Open(const FHitResult& Hit);
	static FString Args(const FHitResult& Hit);
	TSharedPtr<SWebBrowser> Web; TSharedPtr<SWidget> Root;
	bool bWalk = true, bReady = false; float CamT = 0, LookT = 0; FVector LastP = FVector(1e9); double LastYaw = 1e9; FString LastLook;
};

/** Puts an ASFCityUI into every game that is started with -SFInfo, so that no map has to hold one. */
UCLASS()
class USFCityStart : public UWorldSubsystem
{
	GENERATED_BODY()
public:
	virtual void OnWorldBeginPlay(UWorld& W) override;
};
