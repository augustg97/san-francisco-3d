using UnrealBuildTool;
public class SFCity : ModuleRules
{
	public SFCity(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore", "Slate", "SlateCore", "WebBrowser", "Json" });
		if (Target.Platform == UnrealTargetPlatform.Mac) PublicFrameworks.AddRange(new[] { "AppKit", "WebKit" });
	}
}
