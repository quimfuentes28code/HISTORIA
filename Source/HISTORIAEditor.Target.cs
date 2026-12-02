using UnrealBuildTool;
using System.Collections.Generic;

public class HISTORIAEditorTarget : TargetRules
{
	public HISTORIAEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("Historia");
	}
}
