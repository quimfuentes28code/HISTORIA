#include "AguaSubsystem.h"

#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "WaterBodyActor.h"
#include "WaterBodyComponent.h"
#include "WaterZoneActor.h"

void UAguaSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	EngancharAgua();
	// El plugin pone su propio efecto bajo el agua en el mar y los lagos: sumado al nuestro (VistaBajoAgua) queda casi negro
	if (IConsoleVariable* Efecto = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Water.EnableUnderwaterPostProcess")))
	{
		Efecto->Set(0, ECVF_SetByCode);
	}
}

void UAguaSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	TiempoDesdeRevision += DeltaTime;
	if (TiempoDesdeRevision >= 2.f)
	{
		TiempoDesdeRevision = 0.f;
		EngancharAgua();
	}
}

TStatId UAguaSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAguaSubsystem, STATGROUP_Tickables);
}

int32 UAguaSubsystem::EngancharAgua()
{
	UWorld* Mundo = GetWorld();
	if (!Mundo)
	{
		return 0;
	}
	int32 Revisados = 0;
	for (TActorIterator<AWaterBody> It(Mundo); It; ++It)
	{
		UWaterBodyComponent* Cuerpo = It->GetWaterBodyComponent();
		if (!Cuerpo || !Cuerpo->IsRegistered())
		{
			continue;
		}
		AWaterZone* Zona = Cuerpo->GetWaterZone();
		if (!Zona)
		{
			// Sin zona guardada: que la busque el propio plugin
			Cuerpo->UpdateWaterZones();
			Zona = Cuerpo->GetWaterZone();
		}
		if (Zona)
		{
			Zona->AddWaterBodyComponent(Cuerpo);  // si ya estaba apuntado no hace nada
			++Revisados;
		}
	}
	return Revisados;
}
