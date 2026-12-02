#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "LugarDescubrible.generated.h"

class USphereComponent;
class UStaticMeshComponent;
class UTextRenderComponent;

/**
 * Un lugar del mapa que el jugador puede descubrir al acercarse.
 * Se coloca con scripts (Scripts/Python) y cuenta para el marcador "Lugares descubiertos".
 */
UCLASS()
class ALugarDescubrible : public AActor
{
	GENERATED_BODY()

public:
	ALugarDescubrible();

	virtual void Tick(float DeltaSeconds) override;
	virtual void OnConstruction(const FTransform& Transform) override;

	/** Identificador unico (sin espacios). Ej.: "castillo_norte". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Historia|Lugar")
	FName Id;

	/** Nombre que ve el jugador. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Historia|Lugar")
	FText Nombre;

	/** Radio (cm) a partir del cual cuenta como descubierto. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Historia|Lugar", meta = (ClampMin = "100"))
	float RadioDescubrir = 800.f;

	UFUNCTION(BlueprintPure, Category = "Historia|Lugar")
	bool EstaDescubierto() const { return bDescubierto; }

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Historia|Lugar")
	TObjectPtr<USphereComponent> Zona;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Historia|Lugar")
	TObjectPtr<UStaticMeshComponent> Marcador;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Historia|Lugar")
	TObjectPtr<UTextRenderComponent> Rotulo;

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION()
	void AlEntrar(UPrimitiveComponent* Componente, AActor* Otro, UPrimitiveComponent* OtroComponente,
		int32 IndiceCuerpo, bool bBarrido, const FHitResult& Impacto);

	bool bDescubierto = false;
};
