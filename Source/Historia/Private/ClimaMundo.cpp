#include "ClimaMundo.h"

#include "AmbienteNatural.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialParameterCollection.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

static TAutoConsoleVariable<float> CVarHora(TEXT("historia.Hora"), -1.f, TEXT("Pone la hora del juego (0-24). -1 = no tocar"));
static TAutoConsoleVariable<int32> CVarClima(TEXT("historia.Clima"), -1,
	TEXT("Pone el tiempo: 0 despejado, 1 nublado, 2 lluvia, 3 aguacero, 4 tormenta, 5 niebla, 6 viento. -1 = automatico"));
static TAutoConsoleVariable<int32> CVarVerClima(TEXT("historia.ClimaVer"), 0, TEXT("1 = escribe en el registro el estado del tiempo cada 5 s"));
static TAutoConsoleVariable<float> CVarRitmo(TEXT("historia.Ritmo"), 1.f, TEXT("Velocidad del dia (0 = hora parada)"));
static TAutoConsoleVariable<float> CVarParticulas(TEXT("historia.Particulas"), 1.f,
	TEXT("Cantidad de lluvia, nieve, hojas y polen en el aire (0-1)"), ECVF_Scalability);

namespace
{
	constexpr float Latitud = 40.f;
	constexpr float Declinacion = 15.f;

	struct FValores
	{
		float Cubierto, Precipitacion, Viento, Niebla;
	};
	const FValores Tabla[int32(EClima::MAX)] = {
		{0.f, 0.f, 0.25f, 0.f}, {0.6f, 0.f, 0.35f, 0.05f}, {0.8f, 0.4f, 0.4f, 0.2f}, {0.95f, 0.85f, 0.65f, 0.35f},
		{1.f, 1.f, 0.95f, 0.4f}, {0.45f, 0.f, 0.08f, 1.f}, {0.2f, 0.f, 1.f, 0.1f}};

	float Suave(float A, float B, float X)
	{
		return FMath::SmoothStep(0.f, 1.f, FMath::Clamp((X - A) / (B - A), 0.f, 1.f));
	}

	EClima LeerClima(const FString& Texto)
	{
		const TCHAR* Nombres[] = {TEXT("Despejado"), TEXT("Nublado"), TEXT("Lluvia"), TEXT("Aguacero"), TEXT("Tormenta"), TEXT("Niebla"), TEXT("Viento")};
		for (int32 i = 0; i < int32(EClima::MAX); ++i)
		{
			if (Texto == Nombres[i])
			{
				return EClima(i);
			}
		}
		return EClima::Despejado;
	}
}

AClimaMundo::AClimaMundo()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
	RootComponent->SetMobility(EComponentMobility::Movable);
	Imagen = CreateDefaultSubobject<UPostProcessComponent>(TEXT("Imagen"));
	Imagen->SetupAttachment(RootComponent);
	Imagen->bUnbound = true;
	Imagen->Priority = 5.f;
	Imagen->BlendWeight = 0.f;
}

AClimaMundo* AClimaMundo::Obtener(const UWorld* Mundo)
{
	if (Mundo)
	{
		for (TActorIterator<AClimaMundo> It(Mundo); It; ++It)
		{
			return *It;
		}
	}
	return nullptr;
}

void AClimaMundo::BeginPlay()
{
	Super::BeginPlay();
	Coleccion = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Naturaleza/Materiales/MPC_Naturaleza.MPC_Naturaleza"));
	BuscarCielo();
	CrearPiezas();
	bFijo = FParse::Param(FCommandLine::Get(), TEXT("HistoriaFijo"));
	FParse::Value(FCommandLine::Get(), TEXT("HistoriaHora="), Hora);
	FString Texto;
	if (FParse::Value(FCommandLine::Get(), TEXT("HistoriaClima="), Texto))
	{
		Clima = LeerClima(Texto);
		QuedaClima = 1.e9f;
	}
	PonerSol(true);
	int32 Soles = 0;
	for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
	{
		++Soles;
	}
	UE_LOG(LogTemp, Display, TEXT("ClimaMundo: %d luces de sol (uso %s, %.2f), cielo %s, bruma %s, nubes %s (%s), coleccion %s"), Soles,
		Sol ? *Sol->GetOwner()->GetName() : TEXT("ninguna"), SolBase, Cielo ? TEXT("si") : TEXT("no"), Bruma ? TEXT("si") : TEXT("no"),
		Nubes ? TEXT("si") : TEXT("no"), MatNubes ? *MatNubes->Parent->GetName() : TEXT("-"), Coleccion ? TEXT("si") : TEXT("no"));
}

void AClimaMundo::BuscarCielo()
{
	UWorld* Mundo = GetWorld();
	for (TActorIterator<ADirectionalLight> It(Mundo); It; ++It)
	{
		Sol = Cast<UDirectionalLightComponent>(It->GetLightComponent());
		break;
	}
	for (TActorIterator<ASkyLight> It(Mundo); It; ++It)
	{
		Cielo = It->GetLightComponent();
		break;
	}
	for (TActorIterator<AExponentialHeightFog> It(Mundo); It; ++It)
	{
		Bruma = It->GetComponent();
		break;
	}
	for (TActorIterator<AActor> It(Mundo); It && !Nubes; ++It)
	{
		Nubes = It->FindComponentByClass<UVolumetricCloudComponent>();
	}
	if (Sol)
	{
		SolBase = Sol->Intensity;
		ColorSol = Sol->GetLightColor();
		// Se gira el cielo para que, a la hora inicial, el sol este justo donde estaba en el mapa
		const FVector HaciaSol = -Sol->GetForwardVector();
		const float GiroMapa = FMath::RadiansToDegrees(FMath::Atan2(HaciaSol.Y, HaciaSol.X));
		GiroCielo = 0.f;
		const FVector Calculado = DireccionSol(Hora);
		GiroCielo = GiroMapa - FMath::RadiansToDegrees(FMath::Atan2(Calculado.Y, Calculado.X));
	}
	if (Cielo)
	{
		CieloBase = Cielo->Intensity;
	}
	if (Bruma)
	{
		BrumaBase = Bruma->FogDensity;
		Bruma2Base = Bruma->SecondFogData.FogDensity;
		ExtincionBase = Bruma->VolumetricFogExtinctionScale;
	}
	if (Nubes && Nubes->GetMaterial())
	{
		MatNubes = UMaterialInstanceDynamic::Create(Nubes->GetMaterial(), this);
		Nubes->SetMaterial(MatNubes);
		// Nubes del motor (m_SimpleVolumetricCloud): cobertura y densidad de partida
		MatNubes->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("Cloud_GlobalCoverage")), CoberturaBase);
		MatNubes->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("Cloud_GlobalDensity")), DensidadNubesBase);
	}
}

void AClimaMundo::CrearPiezas()
{
	auto Crear = [this](const TCHAR* Malla, const TCHAR* Material) -> UStaticMeshComponent*
	{
		UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Naturaleza/Mallas/%s.%s"), Malla, Malla));
		UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Naturaleza/Materiales/%s.%s"), Material, Material));
		if (!M || !Mat)
		{
			UE_LOG(LogTemp, Warning, TEXT("ClimaMundo: falta %s o %s (Scripts/Python/naturaleza_materiales.py)"), Malla, Material);
			return nullptr;
		}
		UStaticMeshComponent* P = NewObject<UStaticMeshComponent>(this);
		P->SetMobility(EComponentMobility::Movable);
		P->SetStaticMesh(M);
		UMaterialInstanceDynamic* Mid = UMaterialInstanceDynamic::Create(Mat, this);
		P->SetMaterial(0, Mid);
		P->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		P->SetCastShadow(false);
		P->bAffectDistanceFieldLighting = false;
		P->bAffectDynamicIndirectLighting = false;
		P->SetVisibility(false);
		P->SetupAttachment(RootComponent);
		P->RegisterComponent();
		Piezas.Add(P);
		Mats.Add(Mid);
		return P;
	};
	// Todo lo que flota o cae alrededor de la camara (una malla con muchas motas; el material las mueve)
	const TCHAR* Nombres[] = {TEXT("Lluvia"), TEXT("Nieve"), TEXT("Hojas"), TEXT("Petalos"), TEXT("Polen"), TEXT("Ceniza"), TEXT("Polvo")};
	for (const TCHAR* N : Nombres)
	{
		FMotas M;
		M.Nombre = N;
		M.Pieza = Crear(FString(N) == TEXT("Lluvia") ? TEXT("SM_Gotas") : TEXT("SM_Motas"), *FString::Printf(TEXT("MI_Aire_%s"), N));
		M.Mat = M.Pieza ? Cast<UMaterialInstanceDynamic>(M.Pieza->GetMaterial(0)) : nullptr;
		Motas.Add(M);
	}
	Estrellas = Crear(TEXT("SM_Boveda"), TEXT("M_CieloNoche"));
	Relampago = Crear(TEXT("SM_Rayo"), TEXT("M_Rayo"));
}

FVector AClimaMundo::DireccionSol(float H) const
{
	// Hacia donde esta el sol: X = este, Y = sur (como el mapa), girado para cuadrar con la luz original
	const float Angulo = FMath::DegreesToRadians((H - 12.f) * 15.f);
	const float Lat = FMath::DegreesToRadians(Latitud), Dec = FMath::DegreesToRadians(Declinacion);
	const double Z = FMath::Sin(Lat) * FMath::Sin(Dec) + FMath::Cos(Lat) * FMath::Cos(Dec) * FMath::Cos(Angulo);
	const double Oeste = FMath::Cos(Dec) * FMath::Sin(Angulo);
	const double Sur = FMath::Sin(Lat) * FMath::Cos(Dec) * FMath::Cos(Angulo) - FMath::Cos(Lat) * FMath::Sin(Dec);
	return FRotator(0.0, GiroCielo, 0.0).RotateVector(FVector(-Oeste, Sur, Z)).GetSafeNormal();
}

void AClimaMundo::PonerSol(bool bYa)
{
	const FVector HaciaSol = DireccionSol(Hora);
	AlturaSol = FMath::RadiansToDegrees(FMath::Asin(HaciaSol.Z));
	Noche = 1.f - Suave(-9.f, 1.f, AlturaSol);
	if (!Sol)
	{
		return;
	}
	const bool bLuna = AlturaSol < -9.f;
	FVector Hacia = HaciaSol;
	if (bLuna)
	{
		Hacia = DireccionSol(FMath::Fmod(Hora + 12.f, 24.f));
		Hacia.Z = FMath::Max(Hacia.Z, 0.34);
		Hacia.Normalize();
	}
	const FRotator Giro = (-Hacia).Rotation();
	if (bYa || GiroPuesto.Vector().Dot(Giro.Vector()) < FMath::Cos(FMath::DegreesToRadians(PasoSol)))
	{
		GiroPuesto = Giro;
		Sol->SetWorldRotation(Giro);
	}
	// Del sol a la luna sin salto: la luz se apaga a -9 grados (ya no ilumina) y la luna sube despues
	const float Fuerza = bLuna ? 0.045f * Suave(-9.f, -14.f, AlturaSol) : Suave(-9.f, -6.f, AlturaSol);
	const FLinearColor Color = bLuna ? FLinearColor(0.56f, 0.70f, 1.f) : ColorSol;
	// Con el cielo tapado casi no llega sol directo: menos luz y sombras suaves y flojas
	const float Luz = SolBase * Fuerza * FMath::Lerp(1.f, 0.07f, Cubierto * Cubierto) + Destello * 1.2f;
	const float Sombra = FMath::Lerp(1.f, 0.3f, Cubierto);
	if (FMath::Abs(Sombra - Sol->ShadowAmount) > 0.01f)
	{
		Sol->SetShadowAmount(Sombra);
	}
	if (FMath::Abs(Luz - Sol->Intensity) > 0.002f * SolBase)
	{
		Sol->SetIntensity(Luz);
	}
	Sol->SetLightColor(Color);
}

void AClimaMundo::ElegirClima()
{
	// Probabilidades segun donde esta el jugador: despejado, nublado, lluvia, aguacero, tormenta, niebla, viento
	float P[int32(EClima::MAX)] = {50.f, 20.f, 12.f, 5.f, 5.f, 6.f, 4.f};
	auto Poner = [&P](std::initializer_list<float> V) { int32 i = 0; for (float X : V) { P[i++] = X; } };
	if (Seco > 0.5f)
	{
		Poner({72.f, 8.f, 0.f, 0.f, 0.f, 0.f, 20.f});
	}
	else if (Frio > 0.5f)
	{
		Poner({44.f, 18.f, 20.f, 7.f, 0.f, 6.f, 5.f});
	}
	else if (Aqui.Peso(EBioma::Jungla) + Aqui.Peso(EBioma::Pantano) + Aqui.Peso(EBioma::Colgante) > 0.5f)
	{
		Poner({38.f, 16.f, 16.f, 10.f, 8.f, 12.f, 0.f});
	}
	if (Clima != EClima::Despejado)
	{
		P[0] *= 2.f;                      // tras el mal tiempo suele aclarar
		P[int32(Clima)] = 0.f;
	}
	if (Hora > 4.f && Hora < 8.f && Seco < 0.5f)
	{
		P[int32(EClima::Niebla)] *= 3.f;  // niebla de madrugada
	}
	float Total = 0.f;
	for (float V : P)
	{
		Total += V;
	}
	float Tirada = FMath::FRand() * Total;
	for (int32 i = 0; i < int32(EClima::MAX); ++i)
	{
		Tirada -= P[i];
		if (Tirada <= 0.f)
		{
			Clima = EClima(i);
			break;
		}
	}
	QuedaClima = Clima == EClima::Despejado ? FMath::FRandRange(240.f, 480.f) : FMath::FRandRange(130.f, 260.f);
}

void AClimaMundo::Mezclar(float Dt)
{
	const FValores& V = Tabla[int32(Clima)];
	auto Ir = [Dt, this](float& X, float Y, float Segundos)
	{
		X = bPrimera ? Y : FMath::FInterpConstantTo(X, Y, Dt, 1.f / Segundos);
	};
	Ir(Cubierto, V.Cubierto * (1.f - 0.5f * Seco), 45.f);
	// La lluvia no empieza hasta que se ha nublado
	Ir(Precipitacion, Cubierto > V.Cubierto * 0.7f ? V.Precipitacion : 0.f, 30.f);
	Ir(Niebla, V.Niebla, 60.f);
	Racha = 0.5f + 0.5f * FMath::PerlinNoise1D(GetWorld()->GetTimeSeconds() * 0.13f);
	Ir(Viento, V.Viento * (0.65f + 0.7f * Racha), 25.f);
	const float Frias = Aqui.Peso(EBioma::Cordillera) + Aqui.Peso(EBioma::Glaciar) + Aqui.Peso(EBioma::LlanuraNevada) + Aqui.Peso(EBioma::Taiga)
		+ Aqui.Peso(EBioma::Pinar);
	const float Secas = Aqui.Peso(EBioma::Desierto) + Aqui.Peso(EBioma::Canon) + Aqui.Peso(EBioma::Volcanico) + 0.6f * Aqui.Peso(EBioma::BosqueMuerto)
		+ 0.4f * Aqui.Peso(EBioma::Sabana);
	Ir(Frio, FMath::Clamp(Frias, 0.f, 1.f), 12.f);
	Ir(Seco, FMath::Clamp(Secas, 0.f, 1.f), 12.f);
	// El suelo se moja deprisa y se seca despacio
	const float Agua = Precipitacion * (1.f - Frio) * (1.f - Seco);
	Ir(Mojado, FMath::Min(1.f, Agua * 1.6f), Agua > Mojado ? 40.f : 150.f);

	// Lo que flota en el aire segun el bioma
	const float Dia = 1.f - Noche;
	const float Campo = 1.f - Aqui.Protegido;
	const float SinLluvia = 1.f - FMath::Clamp(Precipitacion * 2.f, 0.f, 1.f);
	const float Soplo = 0.5f + Viento;
	auto Objetivo = [this](const TCHAR* Nombre, float Valor)
	{
		for (FMotas& M : Motas)
		{
			if (FCString::Strcmp(M.Nombre, Nombre) == 0)
			{
				M.Objetivo = FMath::Clamp(Valor, 0.f, 1.f) * (1.f - Techo);
			}
		}
	};
	Objetivo(TEXT("Lluvia"), Precipitacion * (1.f - Frio) * (1.f - Seco));
	Objetivo(TEXT("Nieve"), FMath::Max(Precipitacion * Frio, 0.10f * (Aqui.Peso(EBioma::Cordillera) + Aqui.Peso(EBioma::Glaciar)) * Soplo));
	Objetivo(TEXT("Hojas"), Campo * SinLluvia * Soplo * (0.45f * Aqui.Peso(EBioma::BosqueEste) + 0.25f * Aqui.Peso(EBioma::Cerezos)
		+ 0.3f * Aqui.Peso(EBioma::Colgante) + 0.15f * Aqui.Peso(EBioma::Jungla) + 0.12f * Aqui.Peso(EBioma::PraderaEste)));
	Objetivo(TEXT("Petalos"), Campo * SinLluvia * Soplo * 0.8f * Aqui.Peso(EBioma::Cerezos));
	Objetivo(TEXT("Polen"), Dia * Campo * SinLluvia * (0.6f * (Aqui.Peso(EBioma::BosqueEste) + Aqui.Peso(EBioma::PraderaEste) + Aqui.Peso(EBioma::Colgante)
		+ Aqui.Peso(EBioma::Jungla)) + 0.4f * (Aqui.Peso(EBioma::LlanuraOeste) + Aqui.Peso(EBioma::Sabana) + Aqui.Peso(EBioma::Cerezos)
		+ Aqui.Peso(EBioma::Pantano) + Aqui.Peso(EBioma::Islas))));
	Objetivo(TEXT("Ceniza"), 0.6f * Aqui.Peso(EBioma::Volcanico));
	Objetivo(TEXT("Polvo"), FMath::Max(0.f, Viento - 0.15f) * 1.1f * (Aqui.Peso(EBioma::Desierto) + 0.7f * Aqui.Peso(EBioma::Canon)
		+ 0.5f * Aqui.Peso(EBioma::BosqueMuerto) + 0.3f * Aqui.Peso(EBioma::Sabana)));
	for (FMotas& M : Motas)
	{
		M.Cantidad = bPrimera ? M.Objetivo : FMath::FInterpConstantTo(M.Cantidad, M.Objetivo, Dt, Techo > 0.5f ? 1.2f : 0.12f);
	}
}

bool AClimaMundo::BajoTecho(const FVector& Camara) const
{
	// Una casa encima de la camara: dentro no llueve. Los arboles no cuentan (bajo ellos gotea igual)
	FHitResult G;
	if (!GetWorld()->LineTraceSingleByObjectType(G, Camara, Camara + FVector(0.0, 0.0, 1500.0), FCollisionObjectQueryParams(ECC_WorldStatic),
		FCollisionQueryParams(SCENE_QUERY_STAT(Techo), false)))
	{
		return false;
	}
	const FString Clase = G.GetActor() ? G.GetActor()->GetClass()->GetName() : FString();
	return !Clase.Contains(TEXT("Arboles")) && !Clase.Contains(TEXT("Dispersor"));
}

void AClimaMundo::Aplicar(const FVector& Camara)
{
	const bool bBajoAgua = Camara.Z < UMapaNaturaleza::NivelAgua - 5.0;
	const float Particulas = CVarParticulas.GetValueOnGameThread();
	for (FMotas& M : Motas)
	{
		if (!M.Pieza)
		{
			continue;
		}
		const float C = M.Cantidad * Particulas;
		const bool bVer = C > 0.01f && !bBajoAgua;
		if (M.Pieza->IsVisible() != bVer)
		{
			M.Pieza->SetVisibility(bVer);
		}
		if (bVer)
		{
			M.Pieza->SetWorldLocation(Camara);
			M.Mat->SetScalarParameterValue(TEXT("Cantidad"), C);
		}
	}
	if (Estrellas)
	{
		const bool bVer = Noche > 0.02f;
		if (Estrellas->IsVisible() != bVer)
		{
			Estrellas->SetVisibility(bVer);
		}
		if (bVer)
		{
			Estrellas->SetWorldLocationAndRotation(FVector(Camara.X, Camara.Y, 0.0), FRotator(Latitud, 0.f, Hora * 15.f));
		}
	}
	if (Coleccion)
	{
		UWorld* Mundo = GetWorld();
		const APlayerController* Pc = Mundo->GetFirstPlayerController();
		const APawn* Yo = Pc ? Pc->GetPawn() : nullptr;
		const FVector Pies = Yo ? Yo->GetActorLocation() - FVector(0.0, 0.0, Yo->GetSimpleCollisionHalfHeight()) : Camara;
		const double Giro = FMath::DegreesToRadians(35.0 + 25.0 * FMath::PerlinNoise1D(Mundo->GetTimeSeconds() * 0.01f));
		UKismetMaterialLibrary::SetVectorParameterValue(Mundo, Coleccion, TEXT("Jugador"), FLinearColor(Pies.X, Pies.Y, Pies.Z, 1.f));
		UKismetMaterialLibrary::SetVectorParameterValue(Mundo, Coleccion, TEXT("VientoDir"), FLinearColor(FMath::Cos(Giro), FMath::Sin(Giro), 0.f, 0.f));
		UKismetMaterialLibrary::SetScalarParameterValue(Mundo, Coleccion, TEXT("Viento"), Viento);
		UKismetMaterialLibrary::SetScalarParameterValue(Mundo, Coleccion, TEXT("Noche"), Noche);
		UKismetMaterialLibrary::SetScalarParameterValue(Mundo, Coleccion, TEXT("Mojado"), Mojado);
		UKismetMaterialLibrary::SetScalarParameterValue(Mundo, Coleccion, TEXT("Lluvia"), Precipitacion * (1.f - Frio) * (1.f - Seco));
		UKismetMaterialLibrary::SetScalarParameterValue(Mundo, Coleccion, TEXT("Cubierto"), Cubierto);
	}
}

void AClimaMundo::Rayo(const FVector& Camara)
{
	const double Giro = FMath::FRandRange(0.0, 2.0 * PI);
	const double Dist = FMath::FRandRange(90000.0, 420000.0);
	const FVector Donde = Camara + FVector(FMath::Cos(Giro), FMath::Sin(Giro), 0.0) * Dist;
	Destello = FMath::FRandRange(0.6f, 1.f) * FMath::GetMappedRangeValueClamped(FVector2f(90000.f, 420000.f), FVector2f(1.f, 0.45f), float(Dist));
	UltimoTrueno = GetWorld()->GetTimeSeconds() + Dist / 34300.0;
	if (Relampago)
	{
		Relampago->SetWorldLocationAndRotation(FVector(Donde.X, Donde.Y, FMath::Max(0.0, Camara.Z - 20000.0)), FRotator(0.0, FMath::RadiansToDegrees(Giro) + 90.0, 0.0));
		Relampago->SetWorldScale3D(FVector(FMath::FRandRange(0.8, 1.4)));
		Relampago->SetVisibility(true);
	}
	if (AAmbienteNatural* Sonidos = AAmbienteNatural::Obtener(GetWorld()))
	{
		const bool bCerca = Dist < 200000.0;
		Sonidos->SonarDespues(bCerca ? TEXT("trueno") : TEXT("trueno_lejano"), Camara + (Donde - Camara).GetSafeNormal() * 3000.0,
			bCerca ? 1.f : 0.6f, float(Dist / 34300.0));
	}
}

void AClimaMundo::Tick(float Dt)
{
	Super::Tick(Dt);
	const APlayerController* Pc = GetWorld()->GetFirstPlayerController();
	if (!Pc || !Pc->PlayerCameraManager)
	{
		return;
	}
	const FVector Camara = Pc->PlayerCameraManager->GetCameraLocation();
	const UMapaNaturaleza* Mapa = GetWorld()->GetSubsystem<UMapaNaturaleza>();
	if (FVector::DistSquared2D(Camara, UltimaCamara) > FMath::Square(60000.0))
	{
		bPrimera = true;                  // viaje de golpe (prueba o teletransporte): sin transicion
	}
	UltimaCamara = Camara;

	if (!bFijo)
	{
		Hora += Dt * 24.f / (MinutosDia * 60.f) * CVarRitmo.GetValueOnGameThread() * FMath::Lerp(1.f, PrisaNoche, Noche);
		QuedaClima -= Dt;
		if (QuedaClima <= 0.f)
		{
			ElegirClima();
		}
	}
	if (CVarHora.GetValueOnGameThread() >= 0.f)
	{
		Hora = CVarHora.GetValueOnGameThread();
		CVarHora->Set(-1.f, ECVF_SetByConsole);
	}
	if (CVarClima.GetValueOnGameThread() >= 0)
	{
		Clima = EClima(FMath::Min(CVarClima.GetValueOnGameThread(), int32(EClima::MAX) - 1));
		QuedaClima = 60.f;
	}
	Hora = FMath::Fmod(Hora + 24.f, 24.f);

	TiempoLento -= Dt;
	if (TiempoLento <= 0.f || bPrimera)
	{
		TiempoLento = 0.25f;
		if (Mapa)
		{
			Aqui = Mapa->Muestra(Camara.X, Camara.Y);
		}
		Techo = BajoTecho(Camara) ? 1.f : 0.f;
	}
	Mezclar(Dt);

	if (Clima == EClima::Tormenta && Precipitacion > 0.6f && Frio < 0.5f)
	{
		QuedaRayo -= Dt;
		if (QuedaRayo <= 0.f)
		{
			Rayo(Camara);
			QuedaRayo = FMath::FRandRange(5.f, 17.f);
		}
	}
	Destello = FMath::Max(0.f, Destello - Dt * 3.2f);
	if (Relampago && Relampago->IsVisible() && Destello < 0.25f)
	{
		Relampago->SetVisibility(false);
	}
	PonerSol(bPrimera);

	// Niebla: mas densa con lluvia o niebla y de madrugada; en las ciudades, la mitad
	const float Madrugada = Suave(3.5f, 5.5f, Hora) * (1.f - Suave(6.5f, 9.f, Hora)) * (1.f - Seco);
	const float Extra = (5.f * Niebla + 2.2f * Precipitacion + 1.4f * Madrugada) * (1.f - 0.5f * Aqui.Protegido);
	if (Bruma)
	{
		const float D = BrumaBase * (1.f + Extra);
		if (FMath::Abs(D - Bruma->FogDensity) > BrumaBase * 0.02f)
		{
			Bruma->SetFogDensity(D);
			FExponentialHeightFogData Segunda = Bruma->SecondFogData;
			Segunda.FogDensity = Bruma2Base * (1.f + 1.5f * Extra);
			Bruma->SetSecondFogData(Segunda);
			Bruma->SetVolumetricFogExtinctionScale(ExtincionBase * (1.f + 0.3f * Extra));
		}
	}
	if (Cielo)
	{
		const float C = CieloBase * (FMath::Lerp(1.f, 1.25f, Cubierto) + Destello * 3.f + 0.6f * Noche);
		if (FMath::Abs(C - Cielo->Intensity) > 0.01f)
		{
			Cielo->SetIntensity(C);
		}
	}
	if (MatNubes)
	{
		MatNubes->SetScalarParameterValue(TEXT("Cloud_GlobalCoverage"), CoberturaBase + 0.75f * Cubierto);
		MatNubes->SetScalarParameterValue(TEXT("Cloud_GlobalDensity"), DensidadNubesBase * (1.f + 2.f * Cubierto));
		MatNubes->SetScalarParameterValue(TEXT("StormClouds"), Clima == EClima::Tormenta || Clima == EClima::Aguacero ? Precipitacion : 0.f);
	}
	// Imagen: de noche, mas oscura, azulada y con menos color (los ojos ven asi); con mal tiempo, algo apagada
	const float Gris = FMath::Max(Noche, Cubierto);
	Imagen->BlendWeight = Gris > 0.01f ? 1.f : 0.f;
	FPostProcessSettings& S = Imagen->Settings;
	S.bOverride_AutoExposureBias = true;
	S.AutoExposureBias = 0.3f - 1.7f * Noche - 0.7f * Cubierto * (1.f - Noche);
	S.bOverride_ColorSaturation = true;
	S.ColorSaturation = FVector4(1.0, 1.0, 1.0, 1.05 - 0.30 * Noche - 0.14 * Cubierto);
	S.bOverride_ColorGain = true;
	S.ColorGain = FVector4(1.0 - 0.16 * Noche, 1.0 - 0.05 * Noche, 1.0 + 0.10 * Noche, 1.0);

	Aplicar(Camara);
	bPrimera = false;
	TiempoVer -= Dt;
	if (CVarVerClima.GetValueOnGameThread() > 0 && TiempoVer <= 0.f)
	{
		TiempoVer = 5.f;
		UE_LOG(LogTemp, Display, TEXT("Clima: hora %.2f sol %.1f grados luz %.2f, tiempo %d cubierto %.2f lluvia %.2f niebla %.2f viento %.2f frio %.2f seco %.2f mojado %.2f techo %.0f"),
			Hora, AlturaSol, Sol ? Sol->Intensity : -1.f, int32(Clima), Cubierto, Precipitacion, Niebla, Viento, Frio, Seco, Mojado, Techo);
	}
}
