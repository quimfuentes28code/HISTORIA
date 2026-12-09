#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CiudadSector.generated.h"

class UInstancedStaticMeshComponent;
class UPointLightComponent;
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
	 * bViento: deja que el material mueva la malla. Falso con las plantas de packs: su viento usa el centro del objeto y
	 * en las copias ese centro no es el de cada planta, asi que flotan y giran.
	 */
	UFUNCTION(BlueprintCallable, Category = "Historia|Ciudad")
	void AnadirCopias(UStaticMesh* Malla, const TArray<FTransform>& Transformaciones, float DistanciaFin, bool bColision,
		bool bSombra, bool bViento);

	/**
	 * Luces calidas sin sombra (interior de las casas abiertas). Radio y DistanciaFin en cm; Intensidad en candelas.
	 * Solo se encienden cerca, asi que cuestan muy poco.
	 */
	UFUNCTION(BlueprintCallable, Category = "Historia|Ciudad")
	void AnadirLuces(const TArray<FVector>& Puntos, FLinearColor Color, float Intensidad, float Radio, float DistanciaFin);

	/** Numero total de copias. */
	UFUNCTION(BlueprintCallable, Category = "Historia|Ciudad")
	int32 TotalCopias() const;

protected:
	UPROPERTY(VisibleAnywhere, Category = "Ciudad")
	TObjectPtr<USceneComponent> Raiz;

	UPROPERTY(VisibleAnywhere, Category = "Ciudad")
	TArray<TObjectPtr<UInstancedStaticMeshComponent>> Grupos;

	UPROPERTY(VisibleAnywhere, Category = "Ciudad")
	TArray<TObjectPtr<UPointLightComponent>> Luces;
};
