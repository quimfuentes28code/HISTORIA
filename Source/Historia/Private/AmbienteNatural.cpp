#include "AmbienteNatural.h"

#include "Camera/PlayerCameraManager.h"
#include "ClimaMundo.h"
#include "Components/AudioComponent.h"
#include "Components/DecalComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "LandscapeProxy.h"
#include "Materials/MaterialInterface.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundConcurrency.h"
#include "Sound/SoundWave.h"
#include "TimerManager.h"

static TAutoConsoleVariable<float> CVarSonido(TEXT("historia.SonidoNatural"), 1.f, TEXT("Volumen de la naturaleza (0-2)"));

AAmbienteNatural::AAmbienteNatural()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
	RootComponent->SetMobility(EComponentMobility::Movable);
}

AAmbienteNatural* AAmbienteNatural::Obtener(const UWorld* Mundo)
{
	if (Mundo)
	{
		for (TActorIterator<AAmbienteNatural> It(Mundo); It; ++It)
		{
			return *It;
		}
	}
	return nullptr;
}

void AAmbienteNatural::BeginPlay()
{
	Super::BeginPlay();
	auto Atenuacion = [this](float Radio, float Caida)
	{
		USoundAttenuation* A = NewObject<USoundAttenuation>(this);
		A->Attenuation.bAttenuate = true;
		A->Attenuation.bSpatialize = true;
		A->Attenuation.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
		A->Attenuation.dBAttenuationAtMax = -40.f;
		A->Attenuation.AttenuationShapeExtents = FVector(Radio);
		A->Attenuation.FalloffDistance = Caida;
		A->Attenuation.bAttenuateWithLPF = true;
		A->Attenuation.LPFRadiusMin = Caida * 0.25f;
		A->Attenuation.LPFRadiusMax = Caida;
		A->Attenuation.LPFFrequencyAtMax = 2500.f;
		return A;
	};
	Lejos = Atenuacion(1500.f, 16000.f);
	Cerca = Atenuacion(300.f, 3500.f);
	Limite = NewObject<USoundConcurrency>(this);
	Limite->Concurrency.MaxCount = 10;
	Limite->Concurrency.ResolutionRule = EMaxConcurrentResolutionRule::StopQuietest;

	const TCHAR* Nombres[] = {TEXT("pradera"), TEXT("bosque"), TEXT("amanecer"), TEXT("humedal"), TEXT("montana"), TEXT("viento"), TEXT("arroyo"),
		TEXT("mar"), TEXT("grillos"), TEXT("ranas"), TEXT("lluvia"), TEXT("lluvia_fuerte"), TEXT("vendaval"), TEXT("hojas")};
	for (const TCHAR* N : Nombres)
	{
		const FString Ruta = FString::Printf(TEXT("/Game/Naturaleza/Sonidos/B_%s.B_%s"), N, N);
		USoundBase* S = LoadObject<USoundBase>(nullptr, *Ruta);
		UAudioComponent* C = NewObject<UAudioComponent>(this);
		C->bAutoActivate = false;
		C->bAllowSpatialization = false;
		C->SetSound(S);
		C->SetupAttachment(RootComponent);
		C->RegisterComponent();
		Altavoces.Add(C);
		FFondo F;
		F.Nombre = N;
		Fondos.Add(F);
	}
	Lista = {{TEXT("zorzal"), 14.f, 0.5f}, {TEXT("petirrojo"), 18.f, 0.45f}, {TEXT("alondra"), 15.f, 0.5f}, {TEXT("gorrion"), 16.f, 0.4f},
		{TEXT("trepador"), 26.f, 0.4f}, {TEXT("ardilla"), 45.f, 0.35f}, {TEXT("cuervo"), 35.f, 0.6f}, {TEXT("aguila"), 50.f, 0.6f},
		{TEXT("aguila_pescadora"), 50.f, 0.5f}, {TEXT("buho"), 22.f, 0.7f}, {TEXT("chotacabras"), 18.f, 0.45f}, {TEXT("lobo"), 75.f, 0.7f},
		{TEXT("zorro"), 80.f, 0.5f}, {TEXT("ciervo"), 80.f, 0.6f}, {TEXT("colimbo"), 40.f, 0.5f}, {TEXT("grulla"), 45.f, 0.5f},
		{TEXT("rana_verde"), 25.f, 0.45f}, {TEXT("caiman"), 70.f, 0.7f}, {TEXT("abeja"), 28.f, 0.25f}, {TEXT("saltamontes"), 22.f, 0.3f}};
	for (FSuelto& S : Lista)
	{
		S.Queda = FMath::FRandRange(0.2f, 1.f) * S.Cada;
	}
	MatHuella = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Naturaleza/Materiales/M_Huella.M_Huella"));
}

const TArray<TObjectPtr<USoundBase>>& AAmbienteNatural::Variantes(const FString& Nombre)
{
	if (const TArray<TObjectPtr<USoundBase>>* Ya = Cache.Find(Nombre))
	{
		return *Ya;
	}
	TArray<TObjectPtr<USoundBase>>& Nuevas = Cache.Add(Nombre);
	for (int32 i = 1; i <= 5; ++i)
	{
		const FString Activo = FString::Printf(TEXT("P_%s_%d"), *Nombre, i);
		const FString Ruta = FString::Printf(TEXT("/Game/Naturaleza/Sonidos/%s.%s"), *Activo, *Activo);
		if (USoundBase* S = LoadObject<USoundBase>(nullptr, *Ruta, nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			Nuevas.Add(S);
			Guardados.Add(S);
		}
	}
	return Nuevas;
}

void AAmbienteNatural::Sonar(const FString& Nombre, const FVector& Donde, float Volumen, float Tono)
{
	const TArray<TObjectPtr<USoundBase>>& V = Variantes(Nombre);
	const float General = VolumenGeneral * CVarSonido.GetValueOnGameThread();
	if (V.Num() == 0 || General <= 0.f)
	{
		return;
	}
	const bool bPaso = Nombre.StartsWith(TEXT("paso"));
	UGameplayStatics::PlaySoundAtLocation(this, V[FMath::RandRange(0, V.Num() - 1)], Donde, FRotator::ZeroRotator, Volumen * General,
		Tono * FMath::FRandRange(0.94f, 1.06f), 0.f, bPaso ? Cerca : Lejos, bPaso ? nullptr : Limite);
}

void AAmbienteNatural::SonarDespues(const FString& Nombre, const FVector& Donde, float Volumen, float Segundos)
{
	FTimerHandle T;
	GetWorldTimerManager().SetTimer(T, FTimerDelegate::CreateWeakLambda(this, [this, Nombre, Donde, Volumen]()
	{
		Sonar(Nombre, Donde, Volumen);
	}), FMath::Max(0.05f, Segundos), false);
}

void AAmbienteNatural::Objetivos()
{
	const AClimaMundo* C = AClimaMundo::Obtener(GetWorld());
	const float Noche = C ? C->Noche : 0.f;
	const float Hora = C ? C->Hora : 16.f;
	const float Lluvia = C ? C->Precipitacion * (1.f - C->Frio) * (1.f - C->Seco) : 0.f;
	const float Viento = C ? C->Viento : 0.25f;
	const float Frio = C ? C->Frio : 0.f;
	const float Dia = 1.f - Noche;
	const float Calma = 1.f - FMath::Clamp(Lluvia * 1.5f, 0.f, 1.f);      // con lluvia, los animales callan
	const float Alba = FMath::Clamp(1.f - FMath::Abs(Hora - 6.8f) / 1.8f, 0.f, 1.f);
	auto P = [this](EBioma B) { return Aqui.Peso(B); };
	const float Bosque = P(EBioma::BosqueEste) + P(EBioma::Cerezos) + P(EBioma::Colgante) + 0.8f * P(EBioma::Jungla) + 0.6f * P(EBioma::Pinar) + 0.5f * P(EBioma::Taiga);
	const float Prado = P(EBioma::PraderaEste) + P(EBioma::LlanuraOeste) + P(EBioma::Islas) + 0.7f * P(EBioma::Sabana);
	const float Humedo = P(EBioma::Pantano) + 0.7f * P(EBioma::Jungla);
	const float Alto = P(EBioma::Cordillera) + P(EBioma::MontanaOeste) + P(EBioma::Glaciar) + P(EBioma::Volcanico) + 0.6f * P(EBioma::LlanuraNevada);
	const float Arido = P(EBioma::Desierto) + P(EBioma::Canon) + P(EBioma::BosqueMuerto);
	const float Mar = Aqui.A == 0 ? 1.f : FMath::Square(Aqui.Agua) * (1.f - P(EBioma::Pantano));
	const float Templado = (1.f - Frio) * (1.f - Alto);
	const float Valores[] = {
		0.55f * Prado * Dia * Calma,                                              // pradera
		0.55f * Bosque * Dia * Calma * (1.f - 0.5f * Alba),                       // bosque
		0.6f * Alba * (Bosque + Prado) * Calma,                                   // amanecer
		0.6f * Humedo * Calma * (0.5f + 0.5f * Dia),                              // humedal
		0.6f * Alto,                                                              // montana
		FMath::Clamp(0.25f * Viento + 0.5f * Arido * (0.4f + Viento) + 0.3f * Alto * Viento, 0.f, 0.8f),   // viento
		0.f,                                                                      // arroyo (lo ponen los rios)
		0.75f * Mar,                                                              // mar
		0.4f * Noche * Templado * Calma * FMath::Min(1.f, Bosque + Prado + Humedo + 0.4f * Arido),          // grillos
		0.5f * Noche * Calma * FMath::Min(1.f, Humedo + 0.5f * Aqui.Agua * Templado * (Aqui.A ? 1.f : 0.f)), // ranas
		0.7f * FMath::Clamp(Lluvia * 2.2f, 0.f, 1.f) * (1.f - 0.5f * Lluvia),     // lluvia
		0.7f * FMath::Clamp((Lluvia - 0.4f) * 1.8f, 0.f, 1.f),                    // lluvia fuerte
		0.7f * FMath::Clamp((Viento - 0.5f) * 2.f, 0.f, 1.f),                     // vendaval
		0.6f * Bosque * FMath::Clamp(Viento * 1.3f - 0.15f, 0.f, 1.f)};           // hojas
	const float Campo = FMath::Lerp(1.f, 0.6f, Aqui.Protegido);                   // en los pueblos, mas bajo
	for (int32 i = 0; i < Fondos.Num(); ++i)
	{
		Fondos[i].Objetivo = FMath::Clamp(Valores[i], 0.f, 1.f) * Campo;
	}
}

void AAmbienteNatural::Sueltos(float Dt, const FVector& Oido)
{
	const AClimaMundo* C = AClimaMundo::Obtener(GetWorld());
	const float Noche = C ? C->Noche : 0.f;
	const float Dia = 1.f - Noche;
	const float Calma = C ? 1.f - FMath::Clamp(C->Precipitacion * 1.8f, 0.f, 1.f) : 1.f;
	const float Hora = C ? C->Hora : 16.f;
	const float Crepusculo = FMath::Clamp(1.f - FMath::Min(FMath::Abs(Hora - 6.5f), FMath::Abs(Hora - 19.5f)) / 2.f, 0.f, 1.f);
	auto P = [this](EBioma B) { return Aqui.Peso(B); };
	const float Hoja = P(EBioma::BosqueEste) + P(EBioma::Cerezos) + P(EBioma::Colgante);
	const float Conifera = P(EBioma::Pinar) + P(EBioma::Taiga);
	const float Prado = P(EBioma::PraderaEste) + P(EBioma::LlanuraOeste) + P(EBioma::Islas);
	const float Alto = P(EBioma::Cordillera) + P(EBioma::MontanaOeste);
	const float Humedo = P(EBioma::Pantano) + 0.5f * P(EBioma::Jungla);
	const float Orilla = Aqui.A ? Aqui.Agua : 0.5f;
	for (FSuelto& S : Lista)
	{
		const FString N(S.Nombre);
		float Aqui01 = 0.f;
		if (N == TEXT("zorzal")) { Aqui01 = (Hoja + 0.5f * Conifera) * Dia; }
		else if (N == TEXT("petirrojo")) { Aqui01 = (Hoja + 0.5f * Prado) * Dia; }
		else if (N == TEXT("alondra")) { Aqui01 = (Prado + 0.4f * P(EBioma::Sabana)) * Dia; }
		else if (N == TEXT("gorrion")) { Aqui01 = (Prado + 0.6f * P(EBioma::Sabana) + 0.3f * Hoja) * Dia; }
		else if (N == TEXT("trepador")) { Aqui01 = (Conifera + 0.4f * Hoja) * Dia; }
		else if (N == TEXT("ardilla")) { Aqui01 = (Conifera + 0.6f * Hoja) * Dia; }
		else if (N == TEXT("cuervo")) { Aqui01 = (P(EBioma::BosqueMuerto) + 0.5f * Conifera + 0.4f * P(EBioma::LlanuraNevada) + 0.4f * P(EBioma::Canon) + 0.3f * Alto) * Dia; }
		else if (N == TEXT("aguila")) { Aqui01 = (Alto + P(EBioma::Canon) + 0.4f * P(EBioma::Desierto)) * Dia; }
		else if (N == TEXT("aguila_pescadora")) { Aqui01 = Orilla * Dia; }
		else if (N == TEXT("buho")) { Aqui01 = (Hoja + Conifera + 0.3f * Prado) * Noche; }
		else if (N == TEXT("chotacabras")) { Aqui01 = (Prado + P(EBioma::Sabana) + 0.5f * P(EBioma::Canon) + 0.5f * P(EBioma::BosqueMuerto)) * Noche; }
		else if (N == TEXT("lobo")) { Aqui01 = (Conifera + P(EBioma::LlanuraNevada) + 0.4f * Alto + 0.3f * P(EBioma::BosqueEste)) * Noche; }
		else if (N == TEXT("zorro")) { Aqui01 = (Hoja + Conifera + Prado) * Noche; }
		else if (N == TEXT("ciervo")) { Aqui01 = (P(EBioma::BosqueEste) + P(EBioma::Pinar) + 0.5f * P(EBioma::PraderaEste)) * Crepusculo; }
		else if (N == TEXT("colimbo")) { Aqui01 = Orilla * (Noche + Crepusculo) * 0.6f; }
		else if (N == TEXT("grulla")) { Aqui01 = (Humedo + 0.4f * Orilla) * Dia; }
		else if (N == TEXT("rana_verde")) { Aqui01 = Humedo * (0.3f + Noche); }
		else if (N == TEXT("caiman")) { Aqui01 = P(EBioma::Pantano); }
		else if (N == TEXT("abeja")) { Aqui01 = (Prado + 0.5f * Hoja) * Dia; }
		else if (N == TEXT("saltamontes")) { Aqui01 = (Prado + P(EBioma::Sabana)) * Dia; }
		Aqui01 = FMath::Clamp(Aqui01, 0.f, 1.f) * Calma * (1.f - 0.6f * Aqui.Protegido);
		S.Queda -= Dt * Aqui01;
		if (S.Queda <= 0.f)
		{
			S.Queda = S.Cada * FMath::FRandRange(0.5f, 1.7f);
			const bool bInsecto = N == TEXT("abeja") || N == TEXT("saltamontes");
			const double Dist = bInsecto ? FMath::FRandRange(250.0, 900.0) : FMath::FRandRange(2000.0, 8000.0);
			const double Giro = FMath::FRandRange(0.0, 2.0 * PI);
			const double Alt = bInsecto ? -60.0 : N == TEXT("aguila") ? 4000.0 : 500.0;
			Sonar(N, Oido + FVector(FMath::Cos(Giro) * Dist, FMath::Sin(Giro) * Dist, Alt), S.Volumen);
		}
	}
}

FString AAmbienteNatural::TipoSuelo(const FVector& Pies, bool& bBlando) const
{
	bBlando = false;
	if (Pies.Z < UMapaNaturaleza::NivelAgua - 4.0)
	{
		return TEXT("agua");
	}
	FHitResult G;
	if (!GetWorld()->LineTraceSingleByChannel(G, Pies + FVector(0.0, 0.0, 40.0), Pies - FVector(0.0, 0.0, 60.0), ECC_Visibility,
		FCollisionQueryParams(SCENE_QUERY_STAT(Pasos), false, GetWorld()->GetFirstPlayerController()->GetPawn())) || !Cast<ALandscapeProxy>(G.GetActor()))
	{
		return TEXT("roca");            // puentes, tablas, losas y rocas
	}
	if (Aqui.Protegido > 0.7f)
	{
		return TEXT("hierba");
	}
	if (G.ImpactNormal.Z < 0.82f)
	{
		return TEXT("roca");
	}
	const EBioma B = EBioma(Aqui.A);
	switch (B)
	{
	case EBioma::Cordillera: case EBioma::Glaciar: case EBioma::LlanuraNevada: case EBioma::Taiga: case EBioma::Pinar:
		bBlando = true;
		return TEXT("nieve");
	case EBioma::Desierto: case EBioma::Canon:
		bBlando = B == EBioma::Desierto;
		return TEXT("arena");
	case EBioma::Volcanico: case EBioma::BosqueMuerto:
		return TEXT("arena");
	case EBioma::BosqueEste: case EBioma::Cerezos: case EBioma::Colgante: case EBioma::Jungla:
		return TEXT("hojas");
	default:
		break;
	}
	if (Pies.Z < 250.0)
	{
		bBlando = true;                 // playa
		return TEXT("arena");
	}
	return TEXT("hierba");
}

void AAmbienteNatural::Huella(const FVector& Pie, float Giro, float Largo)
{
	if (!MatHuella)
	{
		return;
	}
	constexpr int32 Maximo = 70;
	if (Huellas.Num() < Maximo)
	{
		UDecalComponent* D = NewObject<UDecalComponent>(this);
		D->SetDecalMaterial(MatHuella);
		D->SetUsingAbsoluteLocation(true);
		D->SetUsingAbsoluteRotation(true);
		D->SetFadeScreenSize(0.004f);
		D->RegisterComponent();
		Huellas.Add(D);
		SiguienteHuella = Huellas.Num() - 1;
	}
	else
	{
		SiguienteHuella = (SiguienteHuella + 1) % Maximo;
	}
	UDecalComponent* D = Huellas[SiguienteHuella];
	// El decal proyecta hacia abajo (su eje X) y el largo de la huella va en su eje Z
	D->DecalSize = FVector(18.0, Largo * 0.24, Largo * 0.5);
	D->SetWorldLocationAndRotation(Pie, FRotationMatrix::MakeFromXZ(-FVector::UpVector, FRotator(0.f, Giro, 0.f).Vector()).Rotator());
	D->MarkRenderStateDirty();
}

void AAmbienteNatural::Pasos(float Dt)
{
	const APlayerController* Pc = GetWorld()->GetFirstPlayerController();
	const ACharacter* Yo = Pc ? Cast<ACharacter>(Pc->GetPawn()) : nullptr;
	if (!Yo)
	{
		return;
	}
	const UCharacterMovementComponent* Mov = Yo->GetCharacterMovement();
	const FVector Pies = Yo->GetActorLocation() - FVector(0.0, 0.0, Yo->GetSimpleCollisionHalfHeight());
	const double Paso = FVector::Dist2D(Pies, Antes);
	Antes = Pies;
	const bool bSuelo = Mov->IsMovingOnGround();
	const bool bCae = bEnAire && bSuelo;
	bEnAire = Mov->IsFalling();
	if (Paso > 500.0 || !bSuelo)
	{
		Recorrido = 0.f;
		return;
	}
	const float Vel = float(Yo->GetVelocity().Size2D());
	Recorrido += float(Paso);
	const float Zancada = FMath::GetMappedRangeValueClamped(FVector2f(150.f, 900.f), FVector2f(68.f, 190.f), Vel);
	if (!bCae && Recorrido < Zancada)
	{
		return;
	}
	Recorrido = 0.f;
	bool bBlando = false;
	const FString Suelo = TipoSuelo(Pies, bBlando);
	const float Fuerza = bCae ? 0.8f : (Yo->bIsCrouched ? 0.12f : FMath::GetMappedRangeValueClamped(FVector2f(100.f, 900.f), FVector2f(0.25f, 0.6f), Vel));
	Sonar(TEXT("paso_") + Suelo, Pies, Fuerza, bCae ? 0.85f : 1.f);
	if (bBlando)
	{
		bPieIzquierdo = !bPieIzquierdo;
		const FRotator Giro(0.f, Yo->GetActorRotation().Yaw, 0.f);
		const FVector Lado = FRotationMatrix(Giro).GetScaledAxis(EAxis::Y) * (bPieIzquierdo ? -9.0 : 9.0);
		Huella(Pies + Lado, Giro.Yaw, 29.f);
		if (bCae)
		{
			Huella(Pies - Lado, Giro.Yaw, 29.f);
		}
	}
}

void AAmbienteNatural::Tick(float Dt)
{
	Super::Tick(Dt);
	const APlayerController* Pc = GetWorld()->GetFirstPlayerController();
	const UMapaNaturaleza* Mapa = GetWorld()->GetSubsystem<UMapaNaturaleza>();
	if (!Pc || !Pc->PlayerCameraManager || !Mapa || !Mapa->HayMapa())
	{
		return;
	}
	const FVector Oido = Pc->PlayerCameraManager->GetCameraLocation();
	Pasos(Dt);
	Espera -= Dt;
	if (Espera > 0.f)
	{
		return;
	}
	const float Paso = 0.2f - Espera;
	Espera = 0.2f;
	Aqui = Mapa->Muestra(Oido.X, Oido.Y);
	Objetivos();
	const bool bBajoAgua = Oido.Z < UMapaNaturaleza::NivelAgua - 5.0;
	const float General = VolumenGeneral * CVarSonido.GetValueOnGameThread() * (bBajoAgua ? 0.15f : 1.f);
	for (int32 i = 0; i < Fondos.Num(); ++i)
	{
		FFondo& F = Fondos[i];
		UAudioComponent* C = Altavoces[i];
		F.Volumen = FMath::FInterpConstantTo(F.Volumen, F.Objetivo * General, Paso, 0.22f);
		if (F.Volumen > 0.008f)
		{
			if (!C->IsPlaying() && C->Sound)
			{
				C->Play(FMath::FRandRange(0.f, 20.f));       // cada vez empieza por otro sitio: no se reconoce la repeticion
			}
			C->SetVolumeMultiplier(F.Volumen);
		}
		else if (C->IsPlaying())
		{
			C->Stop();
		}
	}
	if (!bBajoAgua)
	{
		Sueltos(Paso, Oido);
	}
}
