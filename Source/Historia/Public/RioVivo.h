#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "RioVivo.generated.h"

class UAnimSequenceBase;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class USkeletalMesh;
class USkeletalMeshComponent;

/**
 * Peces vivos de un rio y su estanque. Nadan al azar: eligen un sitio cercano, van hacia el curvando, a veces se quedan
 * quietos contra la corriente y huyen si el jugador se acerca. Son pocos: unos sueltos y otros en grupitos de dos o tres.
 * Solo existen alrededor del jugador: los que quedan lejos reaparecen mas adelante, siempre fuera de la vista cercana.
 * Asi un rio de kilometros tiene vida con una docena de peces.
 * Lo rellena Scripts/Python/ciudad_pagoda.py con el recorrido del rio, el estanque y el modelo del pez.
 */
UCLASS()
class ARioVivo : public AActor
{
	GENERATED_BODY()

public:
	ARioVivo();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/** Altura del agua en un punto (solo si esta dentro del rio) */
	bool AlturaRio(const FVector& Punto, double& OutZ) const;

	/** Centro del rio, en el mundo (cm); la Z es la superficie del agua */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Peces")
	TArray<FVector> Recorrido;

	/** Media anchura del agua y de la zona donde nadan (cm) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Peces")
	float MedioAncho = 560.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Peces")
	float MedioAnchoPeces = 260.f;

	/** Estanque ovalado: centro (Z = superficie) y medios ejes (cm). Sin estanque: radios a 0 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Peces")
	FVector Estanque = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Peces")
	FVector2D RadiosEstanque = FVector2D::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Peces")
	TObjectPtr<USkeletalMesh> Malla;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Peces")
	TObjectPtr<UAnimSequenceBase> Nadar;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Peces")
	TObjectPtr<UMaterialInterface> Material;

	/** Escala para que el pez mida 1 m (cada uno sale de 50 a 95 cm) y giro para que mire hacia +X */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Peces")
	FVector EscalaUnMetro = FVector::OneVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Peces")
	float GiroMalla = 0.f;

	/** Centro del modelo sin escalar (cm): el pez gira sobre su centro */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Peces")
	FVector CentroMalla = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Peces", meta = (ClampMin = "0", ClampMax = "120"))
	int32 Cantidad = 13;

	/** Hasta donde hay peces alrededor del jugador (cm) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Peces")
	float Alcance = 4500.f;

private:
	struct FPez
	{
		TObjectPtr<USkeletalMeshComponent> Cuerpo = nullptr;
		FVector Pos = FVector::ZeroVector;
		FVector2D Destino = FVector2D::ZeroVector;
		double Giro = 0.0;
		double Velocidad = 0.0;
		double Crucero = 60.0;
		double Hondo = 30.0;        // bajo la superficie
		double SueloZ = -1.e9;      // fondo del rio bajo el pez
		double Largo = 60.0;
		float Pausa = 0.f;
		float Susto = 0.f;
		float MirarSuelo = 0.f;
		int32 Guia = 0;             // pez al que sigue (el mismo, si va suelto o manda el grupito)
		int32 Tramo = 0;            // punto del recorrido mas cercano
		bool bEnEstanque = false;
		bool bActivo = false;
	};

	TArray<FPez> Peces;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USkeletalMeshComponent>> Cuerpos;

	float EsperaReparto = 0.f;

	int32 TramoCercano(const FVector2D& P) const;
	int32 SeguirTramo(const FVector2D& P, int32 Desde) const;
	bool TramoTranquilo(int32 I) const;
	bool Colocar(FPez& Pez, const FVector& Centro, int32 TramoCentro, bool bLejos);
	void ColocarJunto(FPez& Pez, const FPez& Guia);
	void ElegirDestino(FPez& Pez, int32 Indice, const FVector* HuirDe);
	void Mover(FPez& Pez, int32 Indice, const FVector& Jugador, float Dt);
};
