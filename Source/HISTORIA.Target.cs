using UnrealBuildTool;
using System.Collections.Generic;

public class HISTORIATarget : TargetRules
{
	public HISTORIATarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("Historia");
	}
}
