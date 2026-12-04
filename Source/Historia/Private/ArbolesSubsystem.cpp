#include "ArbolesSubsystem.h"

#include "ArbolesCelda.h"
#include "EngineUtils.h"

#if WITH_EDITOR
#include "Editor.h"
#include "LevelEditorViewport.h"
#endif

void UArbolesSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
#if WITH_EDITOR
	UWorld* Mundo = GetWorld();
	if (!Mundo || Mundo->WorldType != EWorldType::Editor || !GEditor)
	{
		return;
	}

	// Mientras se juega dentro del editor, los arboles del editor sobran
	bool bHayPunto = GEditor->PlayWorld == nullptr;
	FVector Punto = FVector::ZeroVector;
	if (bHayPunto)
	{
		FLevelEditorViewportClient* Visor = GCurrentLevelEditingViewportClient;
		if (!Visor || !Visor->IsPerspective())
		{
			Visor = nullptr;
			for (FLevelEditorViewportClient* V : GEditor->GetLevelViewportClients())
			{
				if (V && V->IsPerspective())
				{
					Visor = V;
					break;
				}
			}
		}
		bHayPunto = Visor != nullptr;
		if (Visor)
		{
			Punto = Visor->GetViewLocation();
		}
	}

	for (TActorIterator<AArbolesCelda> It(Mundo); It; ++It)
	{
		It->ActualizarEditor(bHayPunto, Punto);
	}
#endif
}

TStatId UArbolesSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UArbolesSubsystem, STATGROUP_Tickables);
}
