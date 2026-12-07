#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "EfectosLava.generated.h"

class UInstancedStaticMeshComponent;
class UMaterialInterface;
class UPointLightComponent;
class UStaticMesh;

/**
 * Lo que pasa al tocar la lava: fuego en los pies mientras se pisa (y un momento despues), chispas y una luz que
 * tiembla. Ademas, burbujas que crecen y revientan en la lava cercana al personaje.
 * Por ahora quemarse solo se ve (el juego aun no tiene vida).
 * Las piezas (llamas, burbujas y gotas) son instancias con un cupo fijo: no se crea nada mientras se juega.
 * La lava son los actores con la etiqueta "LavaLiquida" (Scripts/Python/lava_liquida.py).
 */
UCLASS()
class UEfectosLava : public UActorComponent
{
	GENERATED_BODY()

public:
	UEfectosLava();

	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** True si el componente es lava liquida */
	static bool EsLava(const UPrimitiveComponent* Componente);

	/** Donde estan los pies y si ahora pisan lava (lo dice el personaje en cada fotograma) */
	void PonerPies(const FVector& Izquierdo, const FVector& Derecho, bool bEnLava);

	UFUNCTION(BlueprintPure, Category = "Historia|Lava")
	bool EstaArdiendo() const { return Fuego > 0.05f; }

	/** Segundos que sigue el fuego al salir de la lava */
	UPROPERTY(EditAnywhere, Category = "Historia|Lava", meta = (ClampMin = "0.05"))
	float SegundosApagarse = 0.7f;

	/** Llamas por segundo en cada pie */
	UPROPERTY(EditAnywhere, Category = "Historia|Lava", meta = (ClampMin = "0"))
	float LlamasPorSegundo = 34.f;

	/** Burbujas por segundo cerca del personaje, y hasta que distancia (cm) */
	UPROPERTY(EditAnywhere, Category = "Historia|Lava", meta = (ClampMin = "0"))
	float BurbujasPorSegundo = 11.f;

	UPROPERTY(EditAnywhere, Category = "Historia|Lava", meta = (ClampMin = "100"))
	float RadioBurbujas = 2600.f;

private:
	struct FPieza
	{
		FVector Pos = FVector::ZeroVector;
		FVector Vel = FVector::ZeroVector;
		FVector Normal = FVector::UpVector;
		float Edad = 0.f;
		float Vida = 0.f;   // 0 = libre
		float Tamano = 0.f;
		float Semilla = 0.f;
		float Tipo = 0.f;
	};

	UInstancedStaticMeshComponent* CrearPiezas(UStaticMesh* Malla, UMaterialInterface* Material, int32 Cuantas, int32 Datos);
	static FPieza* Libre(TArray<FPieza>& Lista);
	void ActualizarFuego(float Dt);
	void ActualizarBurbujas(float Dt);

	UPROPERTY()
	TObjectPtr<UStaticMesh> MallaPlano;
	UPROPERTY()
	TObjectPtr<UStaticMesh> MallaEsfera;
	UPROPERTY()
	TObjectPtr<UMaterialInterface> MaterialFuego;
	UPROPERTY()
	TObjectPtr<UMaterialInterface> MaterialBurbuja;

	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> Llamas;
	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> Esferas;
	UPROPERTY(Transient)
	TObjectPtr<UPointLightComponent> Luz;

	TArray<FPieza> PiezasFuego;
	TArray<FPieza> PiezasLava;
	TArray<FTransform> Transformaciones;

	FVector Pies[2] = {FVector::ZeroVector, FVector::ZeroVector};
	FVector PiesAntes[2] = {FVector::ZeroVector, FVector::ZeroVector};
	bool bPisandoLava = false;
	float Fuego = 0.f;
	float DeudaLlamas = 0.f;
	float DeudaBurbujas = 0.f;
	/** Segundos desde la ultima vez que se encontro lava cerca */
	float SinLava = 100.f;
	bool bFuegoVisible = false;
	bool bLavaVisible = false;
};
