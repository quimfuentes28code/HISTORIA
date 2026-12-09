#include "CiudadSector.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"

ACiudadSector::ACiudadSector()
{
	PrimaryActorTick.bCanEverTick = false;
	Raiz = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
	Raiz->SetMobility(EComponentMobility::Static);
	RootComponent = Raiz;
}

void ACiudadSector::AnadirCopias(UStaticMesh* Malla, const TArray<FTransform>& Transformaciones, float DistanciaFin,
	bool bColision, bool bSombra, bool bViento)
{
	if (!Malla || Transformaciones.Num() == 0)
	{
		return;
	}
	Modify();
	UInstancedStaticMeshComponent* Ism = NewObject<UInstancedStaticMeshComponent>(this, NAME_None, RF_Transactional);
	Ism->CreationMethod = EComponentCreationMethod::Instance;
	Ism->SetMobility(EComponentMobility::Static);
	Ism->SetupAttachment(Raiz);
	Ism->SetStaticMesh(Malla);
	Ism->SetEvaluateWorldPositionOffset(bViento);
	// UE 5.8 calcula mal la velocidad del viento en los ensamblados Nanite (los cerezos) y el suavizado arrastra las flores
	Ism->bWorldPositionOffsetWritesVelocity = !Malla->GetName().Contains(TEXT("Cerezo"));
	if (bColision)
	{
		Ism->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
	}
	else
	{
		Ism->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
	Ism->SetCastShadow(bSombra);
	Ism->bAffectDistanceFieldLighting = DistanciaFin <= 0.f;
	Ism->SetWorldPositionOffsetDisableDistance(6000); // el viento solo se mueve de cerca
	if (DistanciaFin > 0.f)
	{
		Ism->SetCullDistances(int32(DistanciaFin * 0.8f), int32(DistanciaFin));
	}
	AddInstanceComponent(Ism);
	Ism->RegisterComponent();
	// Despues de registrar: antes no sabe donde esta y las copias quedarian desplazadas
	Ism->AddInstances(Transformaciones, false, true);
	Grupos.Add(Ism);
}

void ACiudadSector::AnadirLuces(const TArray<FVector>& Puntos, FLinearColor Color, float Intensidad, float Radio, float DistanciaFin)
{
	Modify();
	for (const FVector& Punto : Puntos)
	{
		UPointLightComponent* Luz = NewObject<UPointLightComponent>(this, NAME_None, RF_Transactional);
		Luz->CreationMethod = EComponentCreationMethod::Instance;
		Luz->SetupAttachment(Raiz);
		// Movable: sin luz precalculada (el mapa no la usa)
		Luz->SetMobility(EComponentMobility::Movable);
		Luz->IntensityUnits = ELightUnits::Candelas;
		Luz->SetIntensity(Intensidad);
		Luz->SetLightColor(Color);
		Luz->SetAttenuationRadius(Radio);
		Luz->SetSourceRadius(15.f);
		Luz->SetCastShadows(false);
		Luz->MaxDrawDistance = DistanciaFin;
		Luz->MaxDistanceFadeRange = DistanciaFin * 0.25f;
		AddInstanceComponent(Luz);
		Luz->RegisterComponent();
		Luz->SetWorldLocation(Punto);
		Luces.Add(Luz);
	}
}

int32 ACiudadSector::TotalCopias() const
{
	int32 Total = 0;
	for (const UInstancedStaticMeshComponent* Ism : Grupos)
	{
		Total += Ism ? Ism->GetInstanceCount() : 0;
	}
	return Total;
}
