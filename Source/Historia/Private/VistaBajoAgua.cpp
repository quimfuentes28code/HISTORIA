#include "VistaBajoAgua.h"

#include "Camera/CameraComponent.h"
#include "HistoriaCharacter.h"
#include "Materials/MaterialInstanceDynamic.h"

UVistaBajoAgua::UVistaBajoAgua()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostUpdateWork;  // despues de que el brazo haya movido la camara
}

void UVistaBajoAgua::BeginPlay()
{
	Super::BeginPlay();
	// Se carga aqui y no en el constructor: si no, el editor lo tendria siempre en uso y bajo_agua.py no podria rehacerlo
	Material = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materiales/M_BajoAgua.M_BajoAgua"));
	if (Material)
	{
		Copia = UMaterialInstanceDynamic::Create(Material, this);
	}
}

void UVistaBajoAgua::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const AHistoriaCharacter* Dueno = Cast<AHistoriaCharacter>(GetOwner());
	UCameraComponent* Camara = Dueno ? Dueno->Camara.Get() : nullptr;
	if (!Copia || !Camara)
	{
		return;
	}
	const FVector Ojo = Camara->GetComponentLocation();
	double Z = 0.0;
	const bool bAgua = Dueno->AlturaAguaCamara(Ojo, Z);
	bBajoAgua = bAgua && Ojo.Z < Z;
	// Unos centimetros por encima tambien: parte de la pantalla puede estar ya bajo la linea del agua
	const bool bPoner = bAgua && Ojo.Z < Z + 25.0;
	if (bPoner)
	{
		Copia->SetScalarParameterValue(TEXT("Superficie"), static_cast<float>(Z));
	}
	if (bPoner != bPuesto)
	{
		bPuesto = bPoner;
		if (bPoner)
		{
			Camara->PostProcessSettings.AddBlendable(Copia, 1.f);
		}
		else
		{
			Camara->PostProcessSettings.RemoveBlendable(Copia);
		}
	}
}
