#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "MapaNaturaleza.h"
#include "AmbienteNatural.generated.h"

class UAudioComponent;
class UDecalComponent;
class UMaterialInterface;
class USoundAttenuation;
class USoundBase;
class USoundConcurrency;

/**
 * Los sonidos de la naturaleza y el paso del jugador por ella.
 *  - Fondos (viento, hojas, grillos, mar, lluvia...): cada uno sube o baja segun bioma, hora, tiempo y cercania al agua.
 *    Los que no se oyen se paran.
 *  - Sonidos sueltos (pajaros, buhos, lobos, ranas...): salen de vez en cuando de un sitio al azar alrededor.
 *  - Pasos segun el suelo y huellas en la nieve y la arena. Solo mira al personaje: no cambia sus controles.
 * Los sonidos los prepara Tools/descargar_sonidos.py y los importa Scripts/Python/naturaleza_sonidos.py.
 */
UCLASS()
class AAmbienteNatural : public AActor
{
	GENERATED_BODY()

public:
	AAmbienteNatural();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

	static AAmbienteNatural* Obtener(const UWorld* Mundo);

	/** Suena una variante de P_<Nombre>_<n> en un punto. */
	void Sonar(const FString& Nombre, const FVector& Donde, float Volumen = 1.f, float Tono = 1.f);
	void SonarDespues(const FString& Nombre, const FVector& Donde, float Volumen, float Segundos);

	/** Huella en el suelo (se borra sola). Largo en cm. Solo si el suelo es nieve o arena. */
	void Huella(const FVector& Pie, float Giro, float Largo);

	UPROPERTY(EditAnywhere, Category = "Historia|Sonido")
	float VolumenGeneral = 1.f;

private:
	struct FFondo
	{
		FString Nombre;
		float Volumen = 0.f;
		float Objetivo = 0.f;
	};
	struct FSuelto
	{
		const TCHAR* Nombre;
		float Cada;              // segundos de media entre dos, donde mas abunda
		float Volumen;
		float Queda = 0.f;
	};

	void Objetivos();
	void Sueltos(float Dt, const FVector& Oido);
	void Pasos(float Dt);
	FString TipoSuelo(const FVector& Pies, bool& bBlando) const;
	const TArray<TObjectPtr<USoundBase>>& Variantes(const FString& Nombre);

	UPROPERTY(Transient)
	TArray<TObjectPtr<UAudioComponent>> Altavoces;
	UPROPERTY(Transient)
	TArray<TObjectPtr<USoundBase>> Guardados;      // para que no se descarguen
	UPROPERTY(Transient)
	TObjectPtr<USoundAttenuation> Lejos;
	UPROPERTY(Transient)
	TObjectPtr<USoundAttenuation> Cerca;
	UPROPERTY(Transient)
	TObjectPtr<USoundConcurrency> Limite;
	UPROPERTY(Transient)
	TArray<TObjectPtr<UDecalComponent>> Huellas;
	UPROPERTY(Transient)
	TObjectPtr<UMaterialInterface> MatHuella;

	TArray<FFondo> Fondos;
	TArray<FSuelto> Lista;
	TMap<FString, TArray<TObjectPtr<USoundBase>>> Cache;
	FMuestraNaturaleza Aqui;
	float Recorrido = 0.f;
	float Espera = 0.f;
	int32 SiguienteHuella = 0;
	bool bPieIzquierdo = false;
	bool bEnAire = false;
	FVector Antes = FVector::ZeroVector;
};
