#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "PruebaRecorrido.generated.h"

/**
 * Prueba de rendimiento repetible (solo con la opcion -HistoriaRecorrido=archivo.json del juego; si no, no existe).
 * En cada punto del archivo: lleva al personaje, espera a que cargue, saca una foto y avanza en linea recta pegado al
 * suelo mientras apunta cada fotograma (tiempo total, procesador, tarjeta grafica, llamadas de dibujo y memoria).
 * Deja un CSV con todos los fotogramas. Lo lanza y lo resume Tools/medir_recorrido.py.
 */
UCLASS()
class UPruebaRecorrido : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void OnWorldBeginPlay(UWorld& Mundo) override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

private:
	struct FPunto
	{
		FString Nombre;
		FVector Pos = FVector::ZeroVector;
		float Giro = 0.f;
		float Cabeceo = -8.f;
		float Velocidad = 600.f;
		bool bAire = false;
	};

	void Empezar(const FPunto& P);
	double Suelo(double X, double Y, double ZSiNo) const;

	TArray<FPunto> Puntos;
	FString Carpeta;
	FString Filas;
	int32 Indice = -1;
	float Tiempo = 0.f;
	float Espera = 20.f;
	float Medida = 20.f;
	double Ultimo = 0.0;
	bool bFoto = false;
	bool bFin = false;
};
