#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "InputActionValue.h"
#include "HistoriaCharacter.generated.h"

class USpringArmComponent;
class UCameraComponent;
class UStaticMeshComponent;
class UInputAction;
class UInputMappingContext;

/**
 * Personaje del jugador en tercera persona.
 * - WASD / stick izquierdo: moverse.      Raton / stick derecho: mirar.
 * - Espacio / boton A: saltar. Mantener Espacio en el aire: planear.
 * - Shift / gatillo izquierdo: correr.
 * - Ctrl / boton B: agacharse (pasar por debajo de ramas y troncos bajos). Volando o buceando: bajar.
 * - V / boton Y: modo vuelo (para recorrer el mapa). Volando: Espacio sube, Ctrl baja, Shift va muy rapido.
 * - M / boton Vista: abrir o cerrar el mapa del mundo.
 * Los controles se crean en C++ (sin assets de Enhanced Input), para que no haya binarios que fusionar.
 * El cuerpo es provisional (formas basicas); se sustituira por un modelo real mas adelante.
 */
UCLASS()
class AHistoriaCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AHistoriaCharacter();

	virtual void Tick(float DeltaSeconds) override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;
	virtual void NotifyControllerChanged() override;
	virtual void Landed(const FHitResult& Hit) override;

	UFUNCTION(BlueprintPure, Category = "Historia|Movimiento")
	bool EstaPlaneando() const { return bPlaneando; }

	UFUNCTION(BlueprintPure, Category = "Historia|Movimiento")
	bool EstaVolando() const { return bVolando; }

	UFUNCTION(BlueprintPure, Category = "Historia|Mapa")
	bool MapaAbierto() const { return bMapaAbierto; }

	UFUNCTION(BlueprintPure, Category = "Historia|Movimiento")
	bool EstaNadando() const { return bNadando; }

	/** Velocidad nadando (cm/s) y nadando con Shift. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Agua")
	float VelocidadNado = 280.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Agua")
	float VelocidadNadoRapido = 480.f;

	/** Cuanto de la capsula queda bajo el agua al flotar (0..1): con 0,8 asoman la cabeza y los hombros. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Agua")
	float FlotacionHundido = 0.8f;

	// --- Componentes ---
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Historia|Camara")
	TObjectPtr<USpringArmComponent> BrazoCamara;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Historia|Camara")
	TObjectPtr<UCameraComponent> Camara;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Historia|Cuerpo")
	TObjectPtr<UStaticMeshComponent> CuerpoProvisional;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Historia|Cuerpo")
	TObjectPtr<UStaticMeshComponent> NarizProvisional;

	/** Fuego en los pies al pisar lava y burbujas de la lava cercana */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Historia|Lava")
	TObjectPtr<class UEfectosLava> EfectosLava;

	/** Vista azulada y borrosa con la camara bajo el agua */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Historia|Agua")
	TObjectPtr<class UVistaBajoAgua> VistaBajoAgua;

	/** Altura del agua donde esta la camara (mar, lagos, pozas y rios del pueblo) */
	bool AlturaAguaCamara(const FVector& Punto, double& OutZ) const;

	// --- Ajustes (se pueden cambiar en el editor o en una subclase Blueprint) ---
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Movimiento", meta = (ClampMin = "0"))
	float VelocidadAndar = 500.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Movimiento", meta = (ClampMin = "0"))
	float VelocidadCorrer = 900.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Movimiento", meta = (ClampMin = "0"))
	float FuerzaSalto = 700.f;

	/** Velocidad maxima de caida mientras se planea (cm/s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Planeo", meta = (ClampMin = "0"))
	float VelocidadCaidaPlaneo = 250.f;

	/** Multiplicador de gravedad mientras se planea (1 = normal). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Planeo", meta = (ClampMin = "0", ClampMax = "1"))
	float GravedadPlaneo = 0.25f;

	/** Control en el aire mientras se planea (0..1). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Planeo", meta = (ClampMin = "0", ClampMax = "1"))
	float ControlAirePlaneo = 0.8f;

	/** Velocidad en modo vuelo (cm/s) y con Shift. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Vuelo", meta = (ClampMin = "0"))
	float VelocidadVuelo = 4000.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Vuelo", meta = (ClampMin = "0"))
	float VelocidadVueloRapido = 25000.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Camara", meta = (ClampMin = "0.05"))
	float SensibilidadMirar = 1.f;

	/** Cuesta maxima que se sube andando (grados). Mas empinado, resbala (pero se puede frenar, rodear o saltar). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Movimiento", meta = (ClampMin = "10", ClampMax = "80"))
	float CuestaMaxima = 52.f;

	/** Velocidad maxima al resbalar por una cuesta demasiado empinada (cm/s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Movimiento", meta = (ClampMin = "0"))
	float VelocidadResbalar = 320.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Historia|Camara", meta = (ClampMin = "50"))
	float DistanciaCamara = 400.f;

protected:
	virtual void BeginPlay() override;

private:
	// --- Pruebas automaticas (Tools/FotoJuego.ps1): -HistoriaIr=x,y,z,giro,cabeceo;... -HistoriaFoto=segundos ---
	void PrepararFotos();
	void SiguienteFoto();
	TArray<FString> PuntosFoto;
	int32 IndiceFoto = 0;
	float EsperaFoto = 0.f;
	bool bFotoHecha = false;
	FTimerHandle TemporizadorFoto;

	void CrearControles();
	void ActivarControles();

	void Mover(const FInputActionValue& Valor);
	void Mirar(const FInputActionValue& Valor);
	void PulsarSalto();
	void SoltarSalto();
	void EmpezarCorrer();
	void PararCorrer();

	void CambiarVuelo();
	void CambiarMapa();
	void EmpezarBajar();
	void PararBajar();
	void ActualizarAgachado();

	virtual void OnStartCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust) override;
	virtual void OnEndCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust) override;

	/** Postura agachada (las crea Scripts/Python/animaciones_agachado.py); si no existen, solo baja la capsula */
	UPROPERTY()
	TObjectPtr<class UAnimMontage> MontajeAgachadoQuieto;

	UPROPERTY()
	TObjectPtr<class UAnimMontage> MontajeAgachadoAndar;

	TObjectPtr<UAnimMontage> MontajeAgachadoActual;
	float BajadaCuerpoAgachado = 0.f;

	// --- Pies en el suelo: sobre troncos redondos, bordes y cuestas la capsula se apoya con su borde y los pies
	// quedarian en el aire. Cada fotograma se mira el suelo real bajo cada pie y el cuerpo baja lo que falte. ---
	void ActualizarPies(float DeltaSeconds);
	FName HuesoPieIzq;
	FName HuesoPieDer;
	bool bHuesosPieBuscados = false;
	/** Altura de la suela bajo el hueso del pie (cm), medida en la postura de reposo */
	float AlturaSuela = -1.f;
	/** Lo que se baja el cuerpo ahora (cm, negativo = abajo) */
	float BajadaPies = 0.f;
	/** Lo que se hunden los pies en la lava (cm): es espesa, no se anda sobre ella como sobre piedra */
	UPROPERTY(EditAnywhere, Category = "Historia|Lava")
	float HundirEnLava = 11.f;
	/** Lo maximo que se baja el cuerpo para apoyar los pies (cm) */
	UPROPERTY(EditAnywhere, Category = "Historia|Movimiento")
	float BajadaPiesMax = 40.f;

	void EmpezarPlaneo();
	void PararPlaneo();

	UPROPERTY(Transient)
	TObjectPtr<UInputMappingContext> ContextoControles;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> AccionMover;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> AccionMirar;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> AccionSaltar;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> AccionCorrer;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> AccionVolar;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> AccionMapa;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> AccionBajar;

	// --- Nadar (el plugin Water no lo trae: lo hace el propio personaje) ---
	/** Altura de la superficie del agua bajo el personaje (y si hay agua con fondo suficiente). */
	bool SuperficieAgua(const FVector& Punto, double& OutZ) const;
	void ActualizarAgua(float DeltaSeconds);
	void EntrarAgua();
	void SalirAgua();

	/** Volumen de agua (sin forma) que se asigna a la capsula al nadar: activa el modo nadar de Unreal. */
	UPROPERTY(Transient)
	TObjectPtr<class APhysicsVolume> VolumenAgua;

	TArray<TWeakObjectPtr<class AWaterBody>> CuerposAgua;
	TArray<TWeakObjectPtr<class ARioVivo>> Rios;
	/** Con la cabeza bajo el agua, la camara tambien baja (si no, se buceaba viendolo todo desde fuera) */
	void ActualizarCamaraAgua(float DeltaSeconds);
	/** Solo para las fotos de prueba: buceando y quieto */
	bool bBuceoPrueba = false;
	float TiempoBuscarAgua = 0.f;
	/** Tras saltar fuera del agua, un momento sin volver a nadar. */
	float EsperaNadar = 0.f;
	bool bNadando = false;
	double SuperficieZ = 0.0;
	/** Bajo el agua (tras bucear con Ctrl): se queda a esa profundidad hasta que se mantiene Espacio. */
	bool bBuceando = false;
	/** Postura de nado: el cuerpo se tumba al avanzar (sin animacion propia de nadar). */
	void ActualizarPosturaNado(float DeltaSeconds);

	// Cuestas demasiado empinadas: frena el resbalon, deja dirigirse y saltar
	void ActualizarCuesta(float DeltaSeconds);
	bool bEnCuesta = false;
	FVector NormalCuesta = FVector::UpVector;
	float EsperaSaltoCuesta = 0.f;
	float InclinacionNado = 0.f;
	float TiempoBrazada = 0.f;
	FVector CuerpoPosBase = FVector(0.0, 0.0, -96.0);
	FRotator CuerpoRotBase = FRotator(0.0, -90.0, 0.0);
	bool bCuerpoBaseGuardado = false;

	bool bVolando = false;
	bool bSubiendo = false;
	bool bBajando = false;

	/** Mitad de la altura de la capsula agachado (de pie: 96): cabe por huecos de ~1,15 m */
	UPROPERTY(EditAnywhere, Category = "Historia|Movimiento")
	float MediaAlturaAgachado = 58.f;

	UPROPERTY(EditAnywhere, Category = "Historia|Movimiento")
	float VelocidadAgachado = 220.f;
	bool bMapaAbierto = false;
	bool bPlaneando = false;
	bool bCorriendo = false;
	float GravedadNormal = 1.f;
	float ControlAireNormal = 0.35f;
};
