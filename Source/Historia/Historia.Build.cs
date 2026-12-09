using UnrealBuildTool;

public class Historia : ModuleRules
{
	public Historia(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicIncludePaths.Add(ModuleDirectory + "/Public");

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"EnhancedInput",
			"Landscape",
			"Water",
			"RenderCore",
			"RHI",
			"Json"
		});

		// Herramientas para los scripts del editor (HerramientasEditor.cpp)
		if (Target.bBuildEditor)
		{
			PrivateDependencyModuleNames.AddRange(new string[] { "UnrealEd", "ImageWrapper", "Foliage" });
		}
	}
}
