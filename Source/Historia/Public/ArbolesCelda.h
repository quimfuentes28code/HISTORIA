#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ArbolesCelda.generated.h"

class UStaticMesh;
class UHierarchicalInstancedStaticMeshComponent;

/**
 * Un trozo del mapa (por ejemplo 2 x 2 km) con todos sus arboles y plantas como instancias.
 * Una sola pieza dibuja miles de copias de cada malla: mucho mas ligero que un actor por arbol.
 * Lo rellena el script Scripts/Python/colocar_arboles_mapa.py.
 */
UCLASS()
class AArbolesCelda : public AActor
{
	GENERATED_BODY()

public:
	AArbolesCelda();

	/** Anade copias de una malla. Distancias de desaparicion en cm (0 = sin limite). */
	UFUNCTION(BlueprintCallable, Category = "Historia|Arboles")
	void AnadirInstancias(UStaticMesh* Malla, const TArray<FTransform>& Transformaciones, float DistanciaInicioDesvanecer,
		float DistanciaFin, bool bColision);

	/** Borra todas las instancias de este trozo. */
	UFUNCTION(BlueprintCallable, Category = "Historia|Arboles")
	void Vaciar();

	/** Numero total de instancias. */
	UFUNCTION(BlueprintCallable, Category = "Historia|Arboles")
	int32 TotalInstancias() const;

protected:
	UPROPERTY(VisibleAnywhere, Category = "Arboles")
	TObjectPtr<USceneComponent> Raiz;

	UPROPERTY(VisibleAnywhere, Category = "Arboles")
	TArray<TObjectPtr<UHierarchicalInstancedStaticMeshComponent>> Grupos;
};
