#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "MapaNaturaleza.h"
#include "ClimaMundo.generated.h"

class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class UMaterialInstanceDynamic;
class UMaterialParameterCollection;
class UPostProcessComponent;
class USkyLightComponent;
class UStaticMeshComponent;
class UVolumetricCloudComponent;

UENUM(BlueprintType)
enum class EClima : uint8
{
	Despejado, Nublado, Lluvia, Aguacero, Tormenta, Niebla, Viento, MAX
};

/**
 * El tiempo y la hora del Gran Continente: dia y noche, nubes, lluvia o nieve segun el bioma, tormentas, niebla y viento.
 * Usa el sol, el cielo, la niebla y las nubes que ya estan en el mapa (Scripts/Python/ambiente.py) y parte de su aspecto:
 * con el cielo despejado y a la hora inicial, todo se ve como antes.
 * De noche, la misma luz hace de luna (dos soles con sombra costarian el doble).
 * Reparte el estado a todos los materiales con MPC_Naturaleza (viento, noche, suelo mojado, sitio del jugador).
 * Lo crea AHistoriaGameMode. Pruebas: -HistoriaHora=22 -HistoriaClima=Tormenta -HistoriaFijo, o en la consola
 * historia.Hora 22, historia.Clima 4, historia.Ritmo 0.
 */
UCLASS()
class AClimaMundo : public AActor
{
	GENERATED_BODY()

public:
	AClimaMundo();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

	static AClimaMundo* Obtener(const UWorld* Mundo);

	/** Minutos reales que dura un dia entero; la noche pasa mas deprisa. */
	UPROPERTY(EditAnywhere, Category = "Historia|Clima")
	float MinutosDia = 50.f;

	UPROPERTY(EditAnywhere, Category = "Historia|Clima")
	float PrisaNoche = 1.8f;

	/** Grados que gira el sol de cada vez: mover la luz obliga a rehacer las sombras lejanas. */
	UPROPERTY(EditAnywhere, Category = "Historia|Clima")
	float PasoSol = 0.1f;

	// --- Estado, para animales, plantas y sonidos ---
	float Hora = 16.7f;
	float Noche = 0.f;         // 0 dia, 1 noche cerrada
	float Cubierto = 0.f;
	float Precipitacion = 0.f;
	float Viento = 0.25f;
	float Niebla = 0.f;
	float Mojado = 0.f;
	float Frio = 0.f;          // 1 = aqui nieva en vez de llover
	float Seco = 0.f;          // 1 = desierto: ni lluvia ni nieve, polvo
	EClima Clima = EClima::Despejado;
	double UltimoTrueno = -1000.0;
	FMuestraNaturaleza Aqui;

	float Elevacion() const { return AlturaSol; }
	bool EsMalTiempo() const { return Precipitacion > 0.45f; }

private:
	struct FMotas
	{
		const TCHAR* Nombre;
		UStaticMeshComponent* Pieza = nullptr;
		UMaterialInstanceDynamic* Mat = nullptr;
		float Cantidad = 0.f;
		float Objetivo = 0.f;
	};

	void BuscarCielo();
	void CrearPiezas();
	void PonerSol(bool bYa);
	void ElegirClima();
	void Mezclar(float Dt);
	void Aplicar(const FVector& Camara);
	void Rayo(const FVector& Camara);
	FVector DireccionSol(float H) const;
	bool BajoTecho(const FVector& Camara) const;

	UPROPERTY(Transient)
	TObjectPtr<UDirectionalLightComponent> Sol;
	UPROPERTY(Transient)
	TObjectPtr<USkyLightComponent> Cielo;
	UPROPERTY(Transient)
	TObjectPtr<UExponentialHeightFogComponent> Bruma;
	UPROPERTY(Transient)
	TObjectPtr<UVolumetricCloudComponent> Nubes;
	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> MatNubes;
	UPROPERTY(Transient)
	TObjectPtr<UMaterialParameterCollection> Coleccion;
	UPROPERTY(VisibleAnywhere, Category = "Historia|Clima")
	TObjectPtr<UPostProcessComponent> Imagen;
	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Estrellas;
	UPROPERTY(Transient)
	TObjectPtr<UStaticMeshComponent> Relampago;
	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> Piezas;
	UPROPERTY(Transient)
	TArray<TObjectPtr<UMaterialInstanceDynamic>> Mats;

	TArray<FMotas> Motas;
	float AlturaSol = 24.f;
	float GiroCielo = 0.f;
	float SolBase = 8.5f;
	float CieloBase = 1.1f;
	float BrumaBase = 0.02f;
	float Bruma2Base = 0.006f;
	float ExtincionBase = 0.6f;
	FLinearColor ColorSol = FLinearColor::White;
	FRotator GiroPuesto = FRotator::ZeroRotator;
	float QuedaClima = 240.f;
	float QuedaRayo = 5.f;
	float Destello = 0.f;
	float Techo = 0.f;
	float TiempoVer = 0.f;
	float CoberturaBase = -0.2f;
	float DensidadNubesBase = 0.008f;
	float TiempoLento = 0.f;
	float Racha = 0.f;
	bool bFijo = false;
	bool bPrimera = true;
	FVector UltimaCamara = FVector::ZeroVector;
};
