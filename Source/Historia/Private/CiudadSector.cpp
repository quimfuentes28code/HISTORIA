#include "CiudadSector.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"

ACiudadSector::ACiudadSector()
{
	PrimaryActorTick.bCanEverTick = false;
	Raiz = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
	Raiz->SetMobility(EComponentMobility::Static);
	RootComponent = Raiz;
}

void ACiudadSector::AnadirCopias(UStaticMesh* Malla, const TArray<FTransform>& Transformaciones, float DistanciaFin,
	bool bColision, bool bSombra, const TMap<UMaterialInterface*, UMaterialInterface*>& Cambios)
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
	for (int32 i = 0; i < Malla->GetStaticMaterials().Num(); ++i)
	{
		if (UMaterialInterface* const* Nuevo = Cambios.Find(Malla->GetMaterial(i)))
		{
			Ism->SetMaterial(i, *Nuevo);
		}
	}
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

int32 ACiudadSector::TotalCopias() const
{
	int32 Total = 0;
	for (const UInstancedStaticMeshComponent* Ism : Grupos)
	{
		Total += Ism ? Ism->GetInstanceCount() : 0;
	}
	return Total;
}
