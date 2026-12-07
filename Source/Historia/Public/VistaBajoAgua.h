#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "VistaBajoAgua.generated.h"

class UMaterialInstanceDynamic;
class UMaterialInterface;

/**
 * Lo que se ve con la camara bajo el agua: todo azulado, algo borroso y ondulante, lo lejano se pierde en el azul y en el
 * fondo bailan reflejos de luz. Justo en la superficie se ve la linea del agua: media pantalla dentro y media fuera.
 * Vale para cualquier agua del juego (mar, lagos, pozas y el rio del pueblo).
 * El dibujo es el material /Game/Materiales/M_BajoAgua (Scripts/Python/bajo_agua.py).
 */
UCLASS()
class UVistaBajoAgua : public UActorComponent
{
	GENERATED_BODY()

public:
	UVistaBajoAgua();

	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	UFUNCTION(BlueprintPure, Category = "Historia|Agua")
	bool EstaBajoAgua() const { return bBajoAgua; }

private:
	UPROPERTY(Transient)
	TObjectPtr<UMaterialInterface> Material;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> Copia;

	bool bBajoAgua = false;
	bool bPuesto = false;
};
