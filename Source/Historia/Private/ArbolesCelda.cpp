#include "ArbolesCelda.h"

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"

AArbolesCelda::AArbolesCelda()
{
	PrimaryActorTick.bCanEverTick = false;
	Raiz = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
	Raiz->SetMobility(EComponentMobility::Static);
	RootComponent = Raiz;
}

void AArbolesCelda::AnadirInstancias(UStaticMesh* Malla, const TArray<FTransform>& Transformaciones, float DistanciaInicioDesvanecer,
	float DistanciaFin, bool bColision)
{
	if (!Malla || Transformaciones.Num() == 0)
	{
		return;
	}

	// Un grupo por malla: si ya existe se reutiliza
	UHierarchicalInstancedStaticMeshComponent* Grupo = nullptr;
	for (UHierarchicalInstancedStaticMeshComponent* G : Grupos)
	{
		if (G && G->GetStaticMesh() == Malla)
		{
			Grupo = G;
			break;
		}
	}
	if (!Grupo)
	{
		Modify();
		Grupo = NewObject<UHierarchicalInstancedStaticMeshComponent>(this, NAME_None, RF_Transactional);
		Grupo->SetStaticMesh(Malla);
		Grupo->SetMobility(EComponentMobility::Static);
		Grupo->SetupAttachment(Raiz);
		Grupo->SetCullDistances((int32)DistanciaInicioDesvanecer, (int32)DistanciaFin);
		Grupo->SetCollisionEnabled(bColision ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
		Grupo->SetCollisionProfileName(bColision ? UCollisionProfile::BlockAll_ProfileName : UCollisionProfile::NoCollision_ProfileName);
		Grupo->bAffectDistanceFieldLighting = false;
		Grupo->SetCastShadow(true);
		AddInstanceComponent(Grupo);
		Grupo->RegisterComponent();
		Grupos.Add(Grupo);
	}

	// Las transformaciones llegan en coordenadas del mundo
	Grupo->AddInstances(Transformaciones, false, true);
}

void AArbolesCelda::Vaciar()
{
	Modify();
	for (UHierarchicalInstancedStaticMeshComponent* G : Grupos)
	{
		if (G)
		{
			RemoveInstanceComponent(G);
			G->DestroyComponent();
		}
	}
	Grupos.Empty();
}

int32 AArbolesCelda::TotalInstancias() const
{
	int32 Total = 0;
	for (const UHierarchicalInstancedStaticMeshComponent* G : Grupos)
	{
		Total += G ? G->GetInstanceCount() : 0;
	}
	return Total;
}
