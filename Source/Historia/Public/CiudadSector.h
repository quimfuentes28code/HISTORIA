#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CiudadSector.generated.h"

class UInstancedStaticMeshComponent;
class UMaterialInterface;
class UStaticMesh;

/**
 * Un sector de una ciudad: todas sus casas, murallas, farolas... como copias (instancias) de unas pocas mallas.
 * Asi miles de casas cuestan casi lo mismo que unas pocas. Lo rellena Scripts/Python/ciudad_pagoda.py.
 */
UCLASS()
class ACiudadSector : public AActor
{
	GENERATED_BODY()

public:
	ACiudadSector();

	/**
	 * Anade copias de una malla. DistanciaFin: hasta donde se ven, en cm (0 = siempre; para adornos pequenos, 30000 o asi).
	 * Cambios: material original -> material nuevo (por ejemplo, otro color de tejado).
	 */
	UFUNCTION(BlueprintCallable, Category = "Historia|Ciudad")
	void AnadirCopias(UStaticMesh* Malla, const TArray<FTransform>& Transformaciones, float DistanciaFin, bool bColision,
		bool bSombra, const TMap<UMaterialInterface*, UMaterialInterface*>& Cambios);

	/** Numero total de copias. */
	UFUNCTION(BlueprintCallable, Category = "Historia|Ciudad")
	int32 TotalCopias() const;

protected:
	UPROPERTY(VisibleAnywhere, Category = "Ciudad")
	TObjectPtr<USceneComponent> Raiz;

	UPROPERTY(VisibleAnywhere, Category = "Ciudad")
	TArray<TObjectPtr<UInstancedStaticMeshComponent>> Grupos;
};
