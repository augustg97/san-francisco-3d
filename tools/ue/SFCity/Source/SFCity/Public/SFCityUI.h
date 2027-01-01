#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SFCityUI.generated.h"

class SWebBrowser; class SWidget; class UMaterialParameterCollection; enum class EWebBrowserConsoleLogSeverity;
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FSFTime, FString, Time);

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
	UPROPERTY(EditAnywhere, Category = "SF") TObjectPtr<UMaterialParameterCollection> Layers;
	/** day, evening or night, when the button in the page is pressed */
	UPROPERTY(BlueprintAssignable, Category = "SF") FSFTime OnTime;
	UPROPERTY(BlueprintReadOnly, Category = "SF") FString Time = TEXT("day");

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Why) override;
	virtual void Tick(float Dt) override;

private:
	void Say(const FString& Js);
	void Heard(const FString& Message, const FString& Source, int32 Line, EWebBrowserConsoleLogSeverity Severity);
	void Mode(bool bWalking);
	bool Ray(const FVector& From, const FVector& Dir, FHitResult& Hit) const;
	void Open(const FHitResult& Hit);
	static FString Args(const FHitResult& Hit);
	TSharedPtr<SWebBrowser> Web; TSharedPtr<SWidget> Root;
	bool bWalk = true, bReady = false; float CamT = 0, LookT = 0; FVector LastP = FVector(1e9); double LastYaw = 1e9; FString LastLook;
};
