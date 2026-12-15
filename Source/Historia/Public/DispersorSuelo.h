#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DispersorSuelo.generated.h"

class UDatosDispersion;
class UInstancedStaticMeshComponent;
class UStaticMeshComponent;

/**
 * Pone cesped, flores y piedras alrededor de la camara, cada uno apoyado en el suelo con un rayo vertical
 * (el sistema de hierba del landscape los dejaba flotando en este mapa). Trabaja por trozos: crea los que
 * entran en el radio (uno por fotograma, para no dar tirones) y borra los que se quedan lejos.
 * Que poner en cada sitio lo dice el mapa de capas (hierba, bosque, arena, roca).
 * Los trozos se crean un poco mas alla de la distancia a la que se ven (asi no se ve "crecer" el cesped)
 * y con un tiempo maximo por fotograma.
 * Piedras (grupo 1): las cercanas tienen choques; las pequenas que estan al lado del jugador se cambian por
 * piedras con fisica (se pueden empujar; pesan segun su tamano).
 * Lo crea AHistoriaGameMode en L_GranContinente si existe DA_SueloCercano.
 */
UCLASS()
class ADispersorSuelo : public AActor
{
	GENERATED_BODY()

public:
	ADispersorSuelo();

	UPROPERTY(EditAnywhere, Category = "Dispersion")
	TObjectPtr<UDatosDispersion> Datos;

	/** Milisegundos maximos por fotograma para crear trozos nuevos. */
	UPROPERTY(EditAnywhere, Category = "Dispersion")
	float PresupuestoMs = 4.0f;

	/** Distancia (cm) a la que las piedras tienen choques. */
	UPROPERTY(EditAnywhere, Category = "Dispersion|Piedras")
	float DistanciaChoquePiedras = 6000.0f;

	/** Distancia (cm) al jugador a la que una piedra pequena pasa a tener fisica. */
	UPROPERTY(EditAnywhere, Category = "Dispersion|Piedras")
	float RadioSoltarPiedras = 450.0f;

	/** Radio maximo (cm) de una piedra para poder moverla; las mas grandes se quedan fijas. */
	UPROPERTY(EditAnywhere, Category = "Dispersion|Piedras")
	float RadioMaxPiedraSuelta = 90.0f;

	/** Densidad (kg/m3) para calcular el peso de las piedras sueltas. */
	UPROPERTY(EditAnywhere, Category = "Dispersion|Piedras")
	float DensidadPiedra = 1600.0f;

	UPROPERTY(EditAnywhere, Category = "Dispersion|Piedras")
	int32 MaxPiedrasSueltas = 40;

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	struct FTrozo
	{
		TArray<TObjectPtr<UInstancedStaticMeshComponent>> Componentes;
		bool bChoques = false;
	};

	bool CargarCapas();
	/** Pesos (0..1) de hierba, bosque, arena y roca en un punto del mundo. */
	FVector4 PesosEn(double X, double Y) const;
	/** Borra los trozos lejanos y devuelve el trozo que falta mas cercano (false si no falta ninguno). */
	bool ActualizarGrupo(int32 Grupo, const FVector& Camara, FIntPoint& OutFalta, double& OutDist);
	void ActualizarPiedras(const FVector& Jugador);
	void CrearTrozo(int32 Grupo, const FIntPoint& Celda);
	void BorrarTrozo(FTrozo& Trozo);

	/** Mascaras finas de los pueblos (opcionales, Content/DatosJuego/suelo_*.bin: la Ciudad de la pagoda, la aldea E5...):
	 *  sin cesped en caminos, casas ni agua. */
	void CargarMascara();
	float MascaraEn(double X, double Y) const;

	struct FMascaraSuelo
	{
		TArray<uint8> Datos;
		int32 Lado = 0;
		FVector2D Origen = FVector2D::ZeroVector;
		double Tamano = 1.0;
	};
	TArray<FMascaraSuelo> Mascaras;

	TArray<uint8> Capas;
	int32 AnchoCapas = 0;
	int32 AltoCapas = 0;
	TMap<FIntPoint, FTrozo> Trozos[2];
	/** Indices de Datos->Variedades de cada grupo. */
	TArray<int32> VariedadesGrupo[2];
	/** Piedras con fisica (sacadas de las instancias al acercarse el jugador). */
	TArray<TObjectPtr<UStaticMeshComponent>> Sueltas;
	float TiempoPiedras = 0.0f;
};
