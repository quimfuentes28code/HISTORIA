#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AguaSubsystem.generated.h"

/**
 * Arreglo para el plugin Water (UE 5.8): si un cuerpo de agua se carga antes que su zona de agua,
 * la zona no lo apunta en su lista y el agua no se dibuja. Este subsistema vuelve a apuntar cada
 * cuerpo de agua en su zona al empezar la partida y, cada pocos segundos, tambien en el editor.
 * Apuntar uno que ya esta no hace nada, asi que es muy barato.
 */
UCLASS()
class UAguaSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual bool IsTickableInEditor() const override { return true; }

	/** Apunta cada cuerpo de agua del mundo en su zona de agua. Devuelve cuantos ha revisado. */
	UFUNCTION(BlueprintCallable, Category = "Historia|Agua")
	int32 EngancharAgua();

private:
	float TiempoDesdeRevision = 0.f;
};
