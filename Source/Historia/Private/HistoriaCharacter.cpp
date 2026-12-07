#include "HistoriaCharacter.h"

#include "Camera/CameraComponent.h"
#include "EfectosLava.h"
#include "RioVivo.h"
#include "VistaBajoAgua.h"
#include "Components/CapsuleComponent.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "UObject/ConstructorHelpers.h"
#include "EngineUtils.h"
#include "GameFramework/PhysicsVolume.h"
#include "WaterBodyActor.h"
#include "WaterBodyComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/Paths.h"
#include "TimerManager.h"
#include "UnrealClient.h"
#include "Kismet/KismetSystemLibrary.h"

AHistoriaCharacter::AHistoriaCharacter()
{
	PrimaryActorTick.bCanEverTick = true;

	// Capsula del tamano del cuerpo (antes 42 de radio: sobre troncos redondos se apoyaba con el borde y flotaba)
	GetCapsuleComponent()->InitCapsuleSize(34.f, 96.f);

	// La camara gira con el raton; el personaje se orienta hacia donde camina.
	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;

	UCharacterMovementComponent* Movimiento = GetCharacterMovement();
	Movimiento->bOrientRotationToMovement = true;
	Movimiento->RotationRate = FRotator(0.0, 540.0, 0.0);
	Movimiento->JumpZVelocity = FuerzaSalto;
	Movimiento->AirControl = ControlAireNormal;
	Movimiento->MaxWalkSpeed = VelocidadAndar;
	Movimiento->MinAnalogWalkSpeed = 20.f;
	Movimiento->BrakingDecelerationWalking = 2000.f;
	Movimiento->BrakingDecelerationFalling = 1500.f;
	// Cuestas y escalones: sube cuestas de hasta CuestaMaxima grados y pasa por encima de raices y piedras
	Movimiento->SetWalkableFloorAngle(CuestaMaxima);
	Movimiento->MaxStepHeight = 55.f;
	Movimiento->bUseFlatBaseForFloorChecks = true;  // no resbala del borde de una roca
	// Nadar: sin gravedad en el agua (la flotacion la lleva ActualizarAgua)
	Movimiento->GetNavAgentPropertiesRef().bCanSwim = true;
	// Agacharse (Ctrl): capsula mas baja para pasar bajo ramas y troncos; al soltar, se levanta si cabe
	Movimiento->GetNavAgentPropertiesRef().bCanCrouch = true;
	Movimiento->SetCrouchedHalfHeight(MediaAlturaAgachado);
	Movimiento->MaxWalkSpeedCrouched = VelocidadAgachado;
	Movimiento->bCanWalkOffLedgesWhenCrouching = true;
	Movimiento->Buoyancy = 1.f;
	Movimiento->MaxSwimSpeed = VelocidadNado;
	Movimiento->BrakingDecelerationSwimming = 600.f;

	BrazoCamara = CreateDefaultSubobject<USpringArmComponent>(TEXT("BrazoCamara"));
	BrazoCamara->SetupAttachment(RootComponent);
	BrazoCamara->TargetArmLength = DistanciaCamara;
	BrazoCamara->SocketOffset = FVector(0.0, 0.0, 60.0);
	BrazoCamara->bUsePawnControlRotation = true;
	BrazoCamara->bEnableCameraLag = true;
	BrazoCamara->CameraLagSpeed = 12.f;

	Camara = CreateDefaultSubobject<UCameraComponent>(TEXT("Camara"));
	Camara->SetupAttachment(BrazoCamara, USpringArmComponent::SocketName);
	Camara->bUsePawnControlRotation = false;

	EfectosLava = CreateDefaultSubobject<UEfectosLava>(TEXT("EfectosLava"));
	VistaBajoAgua = CreateDefaultSubobject<UVistaBajoAgua>(TEXT("VistaBajoAgua"));

	// Cuerpo: el maniqui de Epic (Quinn) con las animaciones de la plantilla
	// (quieto, andar, correr, saltar, caer). Estan en /Game/Characters/Mannequins.
	static ConstructorHelpers::FObjectFinder<USkeletalMesh> MallaManiqui(TEXT("/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple.SKM_Quinn_Simple"));
	static ConstructorHelpers::FClassFinder<UAnimInstance> AnimacionesManiqui(TEXT("/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed"));
	bool bHayManiqui = MallaManiqui.Succeeded() && AnimacionesManiqui.Succeeded();

	USkeletalMeshComponent* Cuerpo = GetMesh();
	if (bHayManiqui)
	{
		Cuerpo->SetSkeletalMesh(MallaManiqui.Object);
		Cuerpo->SetAnimInstanceClass(AnimacionesManiqui.Class);
		// Los pies a la altura de la base de la capsula y mirando hacia delante (+X).
		Cuerpo->SetRelativeLocation(FVector(0.0, 0.0, -96.0));
		Cuerpo->SetRelativeRotation(FRotator(0.0, -90.0, 0.0));
	}

	// Avatar de VRoid (importado con VRM4U por Scripts/Python/importar_vrm.py). Si existe, sustituye
	// al maniqui. Sus animaciones son las del maniqui pasadas a su esqueleto con el IK Retargeter
	// (Scripts/Python/retarget_avatar.py). La fisica del pelo y la capa la pone el AnimBlueprint
	// "Post" que VRM4U asigna a la malla del avatar.
	static ConstructorHelpers::FObjectFinder<USkeletalMesh> MallaAvatar(TEXT("/Game/Personajes/ElCreadorMK/SK_el_creador_mk.SK_el_creador_mk"));
	static ConstructorHelpers::FClassFinder<UAnimInstance> AnimacionesAvatar(TEXT("/Game/Personajes/ElCreadorMK/Animaciones/ABP_Unarmed"));
	if (MallaAvatar.Succeeded() && AnimacionesAvatar.Succeeded())
	{
		Cuerpo->SetSkeletalMesh(MallaAvatar.Object);
		Cuerpo->SetAnimInstanceClass(AnimacionesAvatar.Class);
		static ConstructorHelpers::FObjectFinder<UAnimMontage> AgachadoQuieto(TEXT("/Game/Personajes/ElCreadorMK/Animaciones/AM_Agachado_Quieto.AM_Agachado_Quieto"));
		static ConstructorHelpers::FObjectFinder<UAnimMontage> AgachadoAndar(TEXT("/Game/Personajes/ElCreadorMK/Animaciones/AM_Agachado_Andar.AM_Agachado_Andar"));
		MontajeAgachadoQuieto = AgachadoQuieto.Succeeded() ? AgachadoQuieto.Object : nullptr;
		MontajeAgachadoAndar = AgachadoAndar.Succeeded() ? AgachadoAndar.Object : nullptr;
		Cuerpo->SetRelativeLocation(FVector(0.0, 0.0, -96.0));
		Cuerpo->SetRelativeRotation(FRotator(0.0, -90.0, 0.0));
		bHayManiqui = true;
	}

	// Cuerpo provisional (cilindro y cono): solo se ve si falta el maniqui.
	CuerpoProvisional = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CuerpoProvisional"));
	CuerpoProvisional->SetupAttachment(GetCapsuleComponent());
	CuerpoProvisional->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	CuerpoProvisional->SetRelativeScale3D(FVector(0.8, 0.8, 1.9));

	NarizProvisional = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("NarizProvisional"));
	NarizProvisional->SetupAttachment(GetCapsuleComponent());
	NarizProvisional->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	NarizProvisional->SetRelativeLocation(FVector(45.0, 0.0, 50.0));
	NarizProvisional->SetRelativeRotation(FRotator(-90.0, 0.0, 0.0));
	NarizProvisional->SetRelativeScale3D(FVector(0.3, 0.3, 0.4));

	if (!bHayManiqui)
	{
		static ConstructorHelpers::FObjectFinder<UStaticMesh> MallaCilindro(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
		static ConstructorHelpers::FObjectFinder<UStaticMesh> MallaCono(TEXT("/Engine/BasicShapes/Cone.Cone"));
		if (MallaCilindro.Succeeded())
		{
			CuerpoProvisional->SetStaticMesh(MallaCilindro.Object);
		}
		if (MallaCono.Succeeded())
		{
			NarizProvisional->SetStaticMesh(MallaCono.Object);
		}
	}
}

void AHistoriaCharacter::BeginPlay()
{
	Super::BeginPlay();

	// Aplica los valores editables (pueden haberse cambiado en el editor).
	UCharacterMovementComponent* Movimiento = GetCharacterMovement();
	Movimiento->JumpZVelocity = FuerzaSalto;
	Movimiento->MaxWalkSpeed = VelocidadAndar;
	Movimiento->SetWalkableFloorAngle(CuestaMaxima);
	GravedadNormal = Movimiento->GravityScale;
	ControlAireNormal = Movimiento->AirControl;
	BrazoCamara->TargetArmLength = DistanciaCamara;

	// Agua: un volumen "de agua" sin forma, que se asigna a mano a la capsula al entrar en el agua
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;
	VolumenAgua = GetWorld()->SpawnActor<APhysicsVolume>(APhysicsVolume::StaticClass(), FTransform::Identity, Params);
	if (VolumenAgua)
	{
		VolumenAgua->bWaterVolume = true;
		VolumenAgua->FluidFriction = 0.6f;
		VolumenAgua->SetActorEnableCollision(false);
	}
	// La capsula no cambia sola de volumen (no hay volumenes de agua con forma en el mapa)
	GetCapsuleComponent()->SetShouldUpdatePhysicsVolume(false);
	Movimiento->MaxSwimSpeed = VelocidadNado;
	PrepararFotos();
}

void AHistoriaCharacter::PrepararFotos()
{
	// Solo para pruebas: Tools/FotoJuego.ps1 abre el juego con -HistoriaIr=... y -HistoriaFoto=segundos.
	// En cada punto (x,y,z en cm, giro y cabeceo de la camara en grados) espera, saca una foto
	// (Saved/Capturas/juego_ir_<n>.png) y pasa al siguiente; al acabar cierra el juego.
	FString Puntos;
	if (!FParse::Value(FCommandLine::Get(), TEXT("HistoriaIr="), Puntos, false))
	{
		return;
	}
	Puntos.ParseIntoArray(PuntosFoto, TEXT(";"), true);
	EsperaFoto = 25.f;
	FParse::Value(FCommandLine::Get(), TEXT("HistoriaFoto="), EsperaFoto);
	IndiceFoto = 0;
	SiguienteFoto();
}

void AHistoriaCharacter::SiguienteFoto()
{
	if (IndiceFoto > 0 && !bFotoHecha)
	{
		// Primero la foto del punto anterior; el cambio de punto, un segundo despues (la foto se toma al
		// final del fotograma: si se mueve ya, sale el sitio nuevo sin cargar)
		const FString Archivo = FPaths::ProjectSavedDir() / TEXT("Capturas") / FString::Printf(TEXT("juego_ir_%d.png"), IndiceFoto - 1);
		FScreenshotRequest::RequestScreenshot(Archivo, false, false);
		bFotoHecha = true;
		GetWorldTimerManager().SetTimer(TemporizadorFoto, this, &AHistoriaCharacter::SiguienteFoto, 1.f, false);
		return;
	}
	bFotoHecha = false;
	if (!PuntosFoto.IsValidIndex(IndiceFoto))
	{
		FTimerHandle Fin;
		GetWorldTimerManager().SetTimer(Fin, [this]()
		{
			UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false);
		}, 3.f, false);
		return;
	}
	TArray<FString> V;
	PuntosFoto[IndiceFoto].ParseIntoArray(V, TEXT(","), true);
	if (V.Num() >= 3)
	{
		const FVector Pos(FCString::Atod(*V[0]), FCString::Atod(*V[1]), FCString::Atod(*V[2]));
		SetActorLocation(Pos, false, nullptr, ETeleportType::TeleportPhysics);
		GetCharacterMovement()->StopMovementImmediately();
		if (V.Num() >= 6 && FCString::Atoi(*V[5]) != 0)
		{
			GetCharacterMovement()->SetMovementMode(MOVE_Flying);  // foto desde el aire: se queda quieto
		}
		else
		{
			GetCharacterMovement()->SetMovementMode(MOVE_Falling);  // que caiga al suelo
		}
		// 7o valor: 1 = agachado (para probar la postura), 2 = buceando sin moverse, 0 = de pie
		UnCrouch();
		bBuceoPrueba = V.Num() >= 7 && FCString::Atoi(*V[6]) == 2;
		if (V.Num() >= 7 && FCString::Atoi(*V[6]) == 1)
		{
			FTimerHandle Agacharse;
			GetWorldTimerManager().SetTimer(Agacharse, [this]() { Crouch(); }, 2.f, false);
		}
		if (AController* C = GetController())
		{
			C->SetControlRotation(FRotator(V.Num() >= 5 ? FCString::Atof(*V[4]) : -10.f, V.Num() >= 4 ? FCString::Atof(*V[3]) : 0.f, 0.f));
		}
	}
	++IndiceFoto;
	GetWorldTimerManager().SetTimer(TemporizadorFoto, this, &AHistoriaCharacter::SiguienteFoto, EsperaFoto, false);
}

bool AHistoriaCharacter::SuperficieAgua(const FVector& Punto, double& OutZ) const
{
	bool bHay = false;
	for (const TWeakObjectPtr<AWaterBody>& Cuerpo : CuerposAgua)
	{
		const UWaterBodyComponent* Comp = Cuerpo.IsValid() ? Cuerpo->GetWaterBodyComponent() : nullptr;
		if (!Comp)
		{
			continue;
		}
		// Lagos: solo si el punto esta dentro de su caja (la consulta da el punto mas cercano aunque este fuera)
		if (Comp->GetWaterBodyType() != EWaterBodyType::Ocean)
		{
			const FBox Caja = Comp->Bounds.GetBox();
			if (Punto.X < Caja.Min.X || Punto.X > Caja.Max.X || Punto.Y < Caja.Min.Y || Punto.Y > Caja.Max.Y)
			{
				continue;
			}
		}
		const EWaterBodyQueryFlags Flags = EWaterBodyQueryFlags::ComputeLocation | EWaterBodyQueryFlags::ComputeDepth
			| EWaterBodyQueryFlags::ComputeImmersionDepth | EWaterBodyQueryFlags::IncludeWaves | EWaterBodyQueryFlags::SimpleWaves;
		const auto Resultado = Comp->TryQueryWaterInfoClosestToWorldLocation(Punto, Flags);
		if (!Resultado.HasValue())
		{
			continue;
		}
		const FWaterBodyQueryResult& R = Resultado.GetValue();
		if (R.IsInExclusionVolume() || R.GetWaterSurfaceDepth() < 60.f)
		{
			continue;  // poca agua (charco u orilla): se anda
		}
		const double Z = R.GetWaterSurfaceLocation().Z;
		if (!bHay || Z > OutZ)
		{
			OutZ = Z;
			bHay = true;
		}
	}
	return bHay;
}

bool AHistoriaCharacter::AlturaAguaCamara(const FVector& Punto, double& OutZ) const
{
	if (SuperficieAgua(Punto, OutZ))
	{
		return true;
	}
	for (const TWeakObjectPtr<ARioVivo>& Rio : Rios)
	{
		if (Rio.IsValid() && Rio->AlturaRio(Punto, OutZ))
		{
			return true;
		}
	}
	return false;
}

void AHistoriaCharacter::ActualizarCamaraAgua(float DeltaSeconds)
{
	// El brazo de la camara sube al mirar hacia abajo. Buceando, se acorta lo justo para que la camara siga bajo el agua
	float Largo = DistanciaCamara;
	double Alto = 60.0;
	double Baja = 0.0;
	const double Cabeza = GetActorLocation().Z + GetCapsuleComponent()->GetScaledCapsuleHalfHeight() - 12.0;
	if (bNadando && bBuceando && Cabeza < SuperficieZ)
	{
		Alto = 25.0;
		const double Cabe = SuperficieZ - 45.0 - GetActorLocation().Z - Alto;  // lo que puede subir la camara
		const double Seno = FMath::Sin(FMath::DegreesToRadians(-GetControlRotation().GetNormalized().Pitch));
		Largo = 320.f;
		if (Seno > 0.05)
		{
			Largo = static_cast<float>(FMath::Clamp(Cabe / Seno, 130.0, 320.0));
		}
		Baja = FMath::Min(0.0, Cabe - FMath::Max(Seno, 0.0) * Largo);
	}
	BrazoCamara->TargetArmLength = FMath::FInterpTo(BrazoCamara->TargetArmLength, Largo, DeltaSeconds, 5.f);
	BrazoCamara->SocketOffset.Z = FMath::FInterpTo(BrazoCamara->SocketOffset.Z, Alto, static_cast<double>(DeltaSeconds), 5.0);
	BrazoCamara->TargetOffset.Z = FMath::FInterpTo(BrazoCamara->TargetOffset.Z, Baja, static_cast<double>(DeltaSeconds), 5.0);
}

void AHistoriaCharacter::EntrarAgua()
{
	if (bNadando || !VolumenAgua)
	{
		return;
	}
	bNadando = true;
	PararPlaneo();
	UCharacterMovementComponent* Movimiento = GetCharacterMovement();
	Movimiento->MaxSwimSpeed = bCorriendo ? VelocidadNadoRapido : VelocidadNado;
	GetCapsuleComponent()->SetPhysicsVolume(VolumenAgua, true);  // Unreal cambia solo al modo nadar
	if (!Movimiento->IsSwimming())
	{
		Movimiento->SetMovementMode(MOVE_Swimming);
	}
}

void AHistoriaCharacter::SalirAgua()
{
	if (!bNadando)
	{
		return;
	}
	bNadando = false;
	bBuceando = false;
	GetCapsuleComponent()->SetPhysicsVolume(GetWorld()->GetDefaultPhysicsVolume(), true);
	UCharacterMovementComponent* Movimiento = GetCharacterMovement();
	if (Movimiento->IsSwimming())
	{
		Movimiento->SetMovementMode(MOVE_Falling);
	}
}

void AHistoriaCharacter::ActualizarAgua(float DeltaSeconds)
{
	// Lista de masas de agua (se repasa de vez en cuando por si se cargan mas)
	TiempoBuscarAgua -= DeltaSeconds;
	if (TiempoBuscarAgua <= 0.f)
	{
		TiempoBuscarAgua = 5.f;
		CuerposAgua.Reset();
		for (TActorIterator<AWaterBody> It(GetWorld()); It; ++It)
		{
			CuerposAgua.Add(*It);
		}
		Rios.Reset();
		for (TActorIterator<ARioVivo> It(GetWorld()); It; ++It)
		{
			Rios.Add(*It);
		}
	}
	if (bVolando)
	{
		SalirAgua();
		return;
	}
	const FVector Pos = GetActorLocation();
	const double MediaAltura = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	double Z = 0.0;
	if (!SuperficieAgua(Pos, Z))
	{
		SalirAgua();
		return;
	}
	SuperficieZ = Z;
	const double Hundido = (Z - (Pos.Z - MediaAltura)) / (2.0 * MediaAltura);  // 0 = pies en la superficie, 1 = cubierto
	EsperaNadar = FMath::Max(0.f, EsperaNadar - DeltaSeconds);
	if (!bNadando && Hundido > 0.62 && EsperaNadar <= 0.f)
	{
		EntrarAgua();
	}
	else if (bNadando && Hundido < 0.42)
	{
		SalirAgua();  // ya hace pie (orilla): anda
		return;
	}
	if (!bNadando)
	{
		return;
	}

	// Controles en el agua:
	//  - Ctrl: bucear hacia abajo (con Shift, mas deprisa).
	//  - Espacio mantenido: subir; al llegar arriba se queda flotando.
	//  - Sin tocar nada: en la superficie flota; bajo el agua se queda casi quieto (sube muy despacio).
	UCharacterMovementComponent* Movimiento = GetCharacterMovement();
	const double Objetivo = Z + MediaAltura - FlotacionHundido * 2.0 * MediaAltura;  // centro de la capsula flotando
	const double Rapido = bCorriendo ? 1.7 : 1.0;
	double VelDeseada = 0.0;
	double Suavidad = 4.0;
	if (bBuceoPrueba)
	{
		bBuceando = true;  // foto de prueba: quieto a esa profundidad
	}
	else if (bBajando)
	{
		bBuceando = true;
		VelDeseada = -220.0 * Rapido;
		Suavidad = 3.0;
	}
	else if (bSubiendo)
	{
		VelDeseada = 260.0 * Rapido;
		Suavidad = 3.0;
		if (Pos.Z >= Objetivo - 20.0)
		{
			bBuceando = false;  // ya esta arriba: vuelve a flotar
		}
	}
	else if (bBuceando)
	{
		VelDeseada = 25.0;  // flota muy poco a poco hacia arriba
		Suavidad = 2.0;
		if (Pos.Z >= Objetivo - 20.0)
		{
			bBuceando = false;
		}
	}
	if (!bBuceando && !bBajando)
	{
		// Muelle suave hacia la altura de flotar (nunca por encima: asi no salta fuera del agua)
		const double Muelle = FMath::Clamp((Objetivo - Pos.Z) * 2.5, -250.0, 250.0);
		VelDeseada = bSubiendo ? FMath::Min(VelDeseada, FMath::Max(Muelle, 0.0)) : Muelle;
	}
	Movimiento->Velocity.Z = FMath::FInterpTo(Movimiento->Velocity.Z, VelDeseada, DeltaSeconds, Suavidad);
}

void AHistoriaCharacter::ActualizarPosturaNado(float DeltaSeconds)
{
	USkeletalMeshComponent* Cuerpo = GetMesh();
	if (!Cuerpo || !Cuerpo->GetSkeletalMeshAsset())
	{
		return;
	}
	if (!bCuerpoBaseGuardado)
	{
		CuerpoPosBase = Cuerpo->GetRelativeLocation();
		CuerpoRotBase = Cuerpo->GetRelativeRotation();
		bCuerpoBaseGuardado = true;
	}
	// Inclinacion deseada (grados, negativo = tumbado hacia delante)
	float Deseada = 0.f;
	float Balanceo = 0.f;
	if (bNadando)
	{
		const FVector Vel = GetCharacterMovement()->Velocity;
		const float VelH = Vel.Size2D();
		const float Avance = FMath::Clamp(VelH / FMath::Max(VelocidadNado, 1.f), 0.f, 1.f);
		// Quieto: casi de pie, moviendo las piernas; nadando: tumbado. Buceando hacia abajo o arriba, de cabeza.
		Deseada = FMath::Lerp(-12.f, -78.f, Avance);
		if (bBajando)
		{
			Deseada = FMath::Lerp(-55.f, -100.f, Avance * 0.5f + 0.5f);
		}
		else if (bSubiendo && bBuceando)
		{
			Deseada = -20.f;
		}
		// Brazadas: el cuerpo rola un poco a cada lado y sube y baja
		TiempoBrazada += DeltaSeconds * FMath::Lerp(2.0f, bCorriendo ? 6.5f : 4.5f, Avance);
		Balanceo = FMath::Sin(TiempoBrazada) * FMath::Lerp(4.f, 14.f, Avance);
	}
	InclinacionNado = FMath::FInterpTo(InclinacionNado, Deseada, DeltaSeconds, 5.f);
	if (!bNadando && FMath::Abs(InclinacionNado) < 0.2f)
	{
		InclinacionNado = 0.f;
		// Agachado la capsula es mas baja: el cuerpo sube lo mismo para que los pies sigan en el suelo
		Cuerpo->SetRelativeLocationAndRotation(CuerpoPosBase + FVector(0.0, 0.0, BajadaCuerpoAgachado + BajadaPies), CuerpoRotBase);
		return;
	}
	// Gira el cuerpo alrededor del centro de la capsula
	const FQuat Giro = FQuat(FRotator(InclinacionNado, 0.f, Balanceo));
	const FVector Pos = Giro.RotateVector(CuerpoPosBase) + FVector(0.0, 0.0, bNadando ? FMath::Sin(TiempoBrazada * 2.f) * 3.0 : 0.0);
	Cuerpo->SetRelativeLocationAndRotation(Pos, Giro * FQuat(CuerpoRotBase));
}

void AHistoriaCharacter::ActualizarPies(float DeltaSeconds)
{
	USkeletalMeshComponent* Cuerpo = GetMesh();
	UCharacterMovementComponent* Mov = GetCharacterMovement();
	if (!Cuerpo || !Cuerpo->GetSkeletalMeshAsset() || !Mov)
	{
		return;
	}
	if (!bHuesosPieBuscados)
	{
		bHuesosPieBuscados = true;
		// Huesos de los dedos del pie (VRoid: J_Bip_L_ToeBase); si no hay, el pie
		TArray<FName> Nombres;
		Cuerpo->GetBoneNames(Nombres);
		auto Buscar = [&Nombres](const TCHAR* Lado, const TCHAR* Parte) -> FName
		{
			for (const FName& N : Nombres)
			{
				const FString S = N.ToString().ToLower();
				if (S.Contains(Parte) && (S.Contains(FString::Printf(TEXT("_%s_"), Lado)) || S.EndsWith(FString::Printf(TEXT("_%s"), Lado))
					|| S.Contains(Lado[0] == TEXT('l') ? TEXT("left") : TEXT("right"))))
				{
					return N;
				}
			}
			return NAME_None;
		};
		HuesoPieIzq = Buscar(TEXT("l"), TEXT("toe"));
		HuesoPieDer = Buscar(TEXT("r"), TEXT("toe"));
		if (HuesoPieIzq.IsNone() || HuesoPieDer.IsNone())
		{
			HuesoPieIzq = Buscar(TEXT("l"), TEXT("foot"));
			HuesoPieDer = Buscar(TEXT("r"), TEXT("foot"));
		}
	}
	float Objetivo = 0.f;
	const bool bEnSuelo = Mov->IsMovingOnGround() && !bNadando && !bVolando && !HuesoPieIzq.IsNone() && !HuesoPieDer.IsNone();
	if (bEnSuelo)
	{
		const FVector PieI = Cuerpo->GetBoneLocation(HuesoPieIzq);
		const FVector PieD = Cuerpo->GetBoneLocation(HuesoPieDer);
		const double Base = GetActorLocation().Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		// Primera vez en suelo llano y quieto: cuanto queda el hueso por encima de la suela
		if (AlturaSuela < 0.f && Mov->CurrentFloor.bBlockingHit && Mov->CurrentFloor.HitResult.ImpactNormal.Z > 0.97
			&& Mov->Velocity.SizeSquared2D() < 1.f && FMath::Abs(BajadaPies) < 0.01f)
		{
			AlturaSuela = (float)FMath::Max(0.0, FMath::Min(PieI.Z, PieD.Z) - (Base - Mov->CurrentFloor.FloorDist));
		}
		if (AlturaSuela >= 0.f)
		{
			FCollisionQueryParams Param(TEXT("PiesSuelo"), false, this);
			FCollisionResponseParams Resp;
			GetCapsuleComponent()->InitSweepCollisionParams(Param, Resp);
			const ECollisionChannel Canal = GetCapsuleComponent()->GetCollisionObjectType();
			double Hueco = TNumericLimits<double>::Max();
			for (const FVector& Pie : {PieI, PieD})
			{
				FHitResult Golpe;
				const FVector Desde(Pie.X, Pie.Y, Base + 30.0);
				const FVector Hasta(Pie.X, Pie.Y, Base - BajadaPiesMax - 30.0);
				if (GetWorld()->LineTraceSingleByChannel(Golpe, Desde, Hasta, Canal, Param, Resp))
				{
					// Hueco entre la suela (sin la bajada actual) y el suelo bajo ese pie
					const double Suela = Pie.Z - BajadaPies - AlturaSuela;
					Hueco = FMath::Min(Hueco, Suela - Golpe.ImpactPoint.Z);
				}
				else
				{
					Hueco = FMath::Min(Hueco, (double)BajadaPiesMax);
				}
			}
			// Solo baja (el pie que mas cerca esta del suelo se apoya); nunca sube por encima de la capsula
			if (Hueco < TNumericLimits<double>::Max())
			{
				Objetivo = -(float)FMath::Clamp(Hueco, 0.0, (double)BajadaPiesMax);
			}
		}
	}
	const bool bEnLava = Mov->IsMovingOnGround() && !bNadando && !bVolando && UEfectosLava::EsLava(Mov->CurrentFloor.HitResult.GetComponent());
	if (bEnLava)
	{
		Objetivo -= HundirEnLava;
	}
	if (EfectosLava)
	{
		const FVector Suelo = GetActorLocation() - FVector(0.0, 0.0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
		const FVector Lado = GetActorRightVector() * 12.0;
		EfectosLava->PonerPies(HuesoPieIzq.IsNone() ? Suelo - Lado : Cuerpo->GetBoneLocation(HuesoPieIzq),
			HuesoPieDer.IsNone() ? Suelo + Lado : Cuerpo->GetBoneLocation(HuesoPieDer), bEnLava);
	}
	BajadaPies = FMath::FInterpTo(BajadaPies, Objetivo, DeltaSeconds, 12.f);
}

void AHistoriaCharacter::CrearControles()
{
	if (ContextoControles)
	{
		return;
	}

	AccionMover = NewObject<UInputAction>(this, TEXT("IA_Mover"));
	AccionMover->ValueType = EInputActionValueType::Axis2D;

	AccionMirar = NewObject<UInputAction>(this, TEXT("IA_Mirar"));
	AccionMirar->ValueType = EInputActionValueType::Axis2D;

	AccionSaltar = NewObject<UInputAction>(this, TEXT("IA_Saltar"));
	AccionSaltar->ValueType = EInputActionValueType::Boolean;

	AccionCorrer = NewObject<UInputAction>(this, TEXT("IA_Correr"));
	AccionCorrer->ValueType = EInputActionValueType::Boolean;

	AccionVolar = NewObject<UInputAction>(this, TEXT("IA_Volar"));
	AccionVolar->ValueType = EInputActionValueType::Boolean;

	AccionMapa = NewObject<UInputAction>(this, TEXT("IA_Mapa"));
	AccionMapa->ValueType = EInputActionValueType::Boolean;

	AccionBajar = NewObject<UInputAction>(this, TEXT("IA_Bajar"));
	AccionBajar->ValueType = EInputActionValueType::Boolean;

	ContextoControles = NewObject<UInputMappingContext>(this, TEXT("IMC_Jugador"));

	// Teclado: X = derecha/izquierda, Y = adelante/atras.
	// "Swizzle" pasa el valor de la tecla al eje Y; "Negate" lo invierte.
	{
		FEnhancedActionKeyMapping& W = ContextoControles->MapKey(AccionMover, EKeys::W);
		W.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(this));

		FEnhancedActionKeyMapping& S = ContextoControles->MapKey(AccionMover, EKeys::S);
		S.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(this));
		S.Modifiers.Add(NewObject<UInputModifierNegate>(this));

		ContextoControles->MapKey(AccionMover, EKeys::D);

		FEnhancedActionKeyMapping& A = ContextoControles->MapKey(AccionMover, EKeys::A);
		A.Modifiers.Add(NewObject<UInputModifierNegate>(this));

		ContextoControles->MapKey(AccionMover, EKeys::Gamepad_Left2D);
	}

	ContextoControles->MapKey(AccionMirar, EKeys::Mouse2D);
	ContextoControles->MapKey(AccionMirar, EKeys::Gamepad_Right2D);

	ContextoControles->MapKey(AccionSaltar, EKeys::SpaceBar);
	ContextoControles->MapKey(AccionSaltar, EKeys::Gamepad_FaceButton_Bottom);

	ContextoControles->MapKey(AccionCorrer, EKeys::LeftShift);
	ContextoControles->MapKey(AccionCorrer, EKeys::Gamepad_LeftTrigger);

	ContextoControles->MapKey(AccionVolar, EKeys::V);
	ContextoControles->MapKey(AccionVolar, EKeys::Gamepad_FaceButton_Top);
	ContextoControles->MapKey(AccionMapa, EKeys::M);
	ContextoControles->MapKey(AccionMapa, EKeys::Gamepad_Special_Left);
	ContextoControles->MapKey(AccionBajar, EKeys::LeftControl);
	ContextoControles->MapKey(AccionBajar, EKeys::Gamepad_FaceButton_Right);
}

void AHistoriaCharacter::ActivarControles()
{
	CrearControles();

	if (APlayerController* PC = Cast<APlayerController>(Controller))
	{
		if (ULocalPlayer* Jugador = PC->GetLocalPlayer())
		{
			if (UEnhancedInputLocalPlayerSubsystem* Subsistema = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(Jugador))
			{
				Subsistema->RemoveMappingContext(ContextoControles);
				Subsistema->AddMappingContext(ContextoControles, 0);
			}
		}
	}
}

void AHistoriaCharacter::NotifyControllerChanged()
{
	Super::NotifyControllerChanged();
	ActivarControles();
}

void AHistoriaCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);
	CrearControles();

	UEnhancedInputComponent* Entrada = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	if (!Entrada)
	{
		UE_LOG(LogTemp, Error, TEXT("HISTORIA: el InputComponent no es de Enhanced Input. Revisa Config/DefaultInput.ini."));
		return;
	}

	Entrada->BindAction(AccionMover, ETriggerEvent::Triggered, this, &AHistoriaCharacter::Mover);
	Entrada->BindAction(AccionMirar, ETriggerEvent::Triggered, this, &AHistoriaCharacter::Mirar);
	Entrada->BindAction(AccionSaltar, ETriggerEvent::Started, this, &AHistoriaCharacter::PulsarSalto);
	Entrada->BindAction(AccionSaltar, ETriggerEvent::Completed, this, &AHistoriaCharacter::SoltarSalto);
	Entrada->BindAction(AccionCorrer, ETriggerEvent::Started, this, &AHistoriaCharacter::EmpezarCorrer);
	Entrada->BindAction(AccionCorrer, ETriggerEvent::Completed, this, &AHistoriaCharacter::PararCorrer);
	Entrada->BindAction(AccionVolar, ETriggerEvent::Started, this, &AHistoriaCharacter::CambiarVuelo);
	Entrada->BindAction(AccionMapa, ETriggerEvent::Started, this, &AHistoriaCharacter::CambiarMapa);
	Entrada->BindAction(AccionBajar, ETriggerEvent::Started, this, &AHistoriaCharacter::EmpezarBajar);
	Entrada->BindAction(AccionBajar, ETriggerEvent::Completed, this, &AHistoriaCharacter::PararBajar);

	ActivarControles();
}

void AHistoriaCharacter::Mover(const FInputActionValue& Valor)
{
	if (!Controller)
	{
		return;
	}

	const FVector2D Eje = Valor.Get<FVector2D>();
	if (bVolando)
	{
		// Volando se avanza hacia donde mira la camara (tambien hacia arriba o abajo).
		const FRotationMatrix MatrizVuelo(Controller->GetControlRotation());
		AddMovementInput(MatrizVuelo.GetUnitAxis(EAxis::X), Eje.Y);
		AddMovementInput(MatrizVuelo.GetUnitAxis(EAxis::Y), Eje.X);
		return;
	}
	const FRotator SoloGiro(0.0, Controller->GetControlRotation().Yaw, 0.0);
	const FRotationMatrix Matriz(SoloGiro);

	AddMovementInput(Matriz.GetUnitAxis(EAxis::X), Eje.Y);
	AddMovementInput(Matriz.GetUnitAxis(EAxis::Y), Eje.X);
}

void AHistoriaCharacter::Mirar(const FInputActionValue& Valor)
{
	const FVector2D Eje = Valor.Get<FVector2D>() * SensibilidadMirar;
	AddControllerYawInput(Eje.X);
	AddControllerPitchInput(-Eje.Y);
}

void AHistoriaCharacter::PulsarSalto()
{
	if (bVolando)
	{
		bSubiendo = true;
		return;
	}
	if (bNadando)
	{
		// Nadando: mantener Espacio sube (ActualizarAgua). Si ya flota en la superficie, salta fuera
		// (sirve para subir a una orilla o a una roca).
		bSubiendo = true;
		if (!bBuceando && GetActorLocation().Z > SuperficieZ - GetCapsuleComponent()->GetScaledCapsuleHalfHeight())
		{
			bSubiendo = false;
			SalirAgua();
			EsperaNadar = 0.6f;
			LaunchCharacter(FVector(0.0, 0.0, FuerzaSalto * 0.8), false, true);
		}
		return;
	}
	if (GetCharacterMovement()->IsFalling() && bEnCuesta && EsperaSaltoCuesta <= 0.f)
	{
		// Resbalando por una cuesta: salta (hacia donde se pulse, o separandose de la cuesta)
		EsperaSaltoCuesta = 0.5f;
		FVector Dir = GetLastMovementInputVector().GetSafeNormal2D();
		if (Dir.IsNearlyZero())
		{
			Dir = FVector(NormalCuesta.X, NormalCuesta.Y, 0.0).GetSafeNormal();
		}
		LaunchCharacter(Dir * 260.0 + FVector(0.0, 0.0, FuerzaSalto * 0.85), true, true);
	}
	else if (GetCharacterMovement()->IsFalling())
	{
		EmpezarPlaneo();
	}
	else
	{
		Jump();
	}
}

void AHistoriaCharacter::SoltarSalto()
{
	bSubiendo = false;
	StopJumping();
	PararPlaneo();
}

void AHistoriaCharacter::EmpezarBajar()
{
	bBajando = true;
	// En el suelo, Ctrl agacha; volando o en el agua sigue sirviendo para bajar
	if (!bVolando && !bNadando)
	{
		Crouch();
	}
}

void AHistoriaCharacter::PararBajar()
{
	bBajando = false;
	UnCrouch();  // si no cabe de pie, Unreal lo deja agachado hasta que salga del hueco
}

void AHistoriaCharacter::OnStartCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust)
{
	Super::OnStartCrouch(HalfHeightAdjust, ScaledHalfHeightAdjust);
	BajadaCuerpoAgachado = ScaledHalfHeightAdjust;
}

void AHistoriaCharacter::OnEndCrouch(float HalfHeightAdjust, float ScaledHalfHeightAdjust)
{
	Super::OnEndCrouch(HalfHeightAdjust, ScaledHalfHeightAdjust);
	BajadaCuerpoAgachado = 0.f;
}

void AHistoriaCharacter::ActualizarAgachado()
{
	UAnimInstance* Anim = GetMesh() ? GetMesh()->GetAnimInstance() : nullptr;
	if (!Anim)
	{
		return;
	}
	// Si empieza a volar o a nadar agachado, se levanta
	if (bIsCrouched && (bVolando || bNadando))
	{
		UnCrouch();
	}
	UAnimMontage* Deseado = nullptr;
	if (bIsCrouched)
	{
		const bool bAndando = GetCharacterMovement()->Velocity.Size2D() > 15.0;
		Deseado = bAndando && MontajeAgachadoAndar ? MontajeAgachadoAndar : MontajeAgachadoQuieto;
	}
	if (Deseado != MontajeAgachadoActual)
	{
		if (MontajeAgachadoActual)
		{
			Anim->Montage_Stop(0.2f, MontajeAgachadoActual);
		}
		MontajeAgachadoActual = Deseado;
		if (Deseado)
		{
			Anim->Montage_Play(Deseado, 1.f);
			// En bucle: la seccion se repite a si misma
			const FName Seccion = Deseado->GetSectionName(0);
			Anim->Montage_SetNextSection(Seccion, Seccion, Deseado);
		}
	}
	if (MontajeAgachadoActual == MontajeAgachadoAndar && MontajeAgachadoAndar)
	{
		// La animacion de andar agachado va al ritmo de la velocidad
		const float Ritmo = FMath::Clamp(GetCharacterMovement()->Velocity.Size2D() / FMath::Max(VelocidadAgachado, 1.f), 0.4f, 1.3f);
		Anim->Montage_SetPlayRate(MontajeAgachadoAndar, Ritmo);
	}
}

void AHistoriaCharacter::EmpezarCorrer()
{
	bCorriendo = true;
	GetCharacterMovement()->MaxWalkSpeed = VelocidadCorrer;
	GetCharacterMovement()->MaxFlySpeed = VelocidadVueloRapido;
	GetCharacterMovement()->MaxSwimSpeed = VelocidadNadoRapido;
}

void AHistoriaCharacter::PararCorrer()
{
	bCorriendo = false;
	GetCharacterMovement()->MaxWalkSpeed = VelocidadAndar;
	GetCharacterMovement()->MaxFlySpeed = VelocidadVuelo;
	GetCharacterMovement()->MaxSwimSpeed = VelocidadNado;
}

void AHistoriaCharacter::CambiarVuelo()
{
	UCharacterMovementComponent* Movimiento = GetCharacterMovement();
	bVolando = !bVolando;
	PararPlaneo();
	if (bVolando)
	{
		Movimiento->MaxFlySpeed = bCorriendo ? VelocidadVueloRapido : VelocidadVuelo;
		Movimiento->MaxAcceleration = 20000.f;
		Movimiento->BrakingDecelerationFlying = 12000.f;
		Movimiento->bOrientRotationToMovement = false;
		Movimiento->SetMovementMode(MOVE_Flying);
	}
	else
	{
		Movimiento->MaxAcceleration = 2048.f;
		Movimiento->bOrientRotationToMovement = true;
		Movimiento->SetMovementMode(MOVE_Falling);  // cae al suelo (se puede planear con Espacio)
	}
}

void AHistoriaCharacter::CambiarMapa()
{
	bMapaAbierto = !bMapaAbierto;
}

void AHistoriaCharacter::EmpezarPlaneo()
{
	if (bPlaneando)
	{
		return;
	}
	bPlaneando = true;
	UCharacterMovementComponent* Movimiento = GetCharacterMovement();
	Movimiento->GravityScale = GravedadPlaneo;
	Movimiento->AirControl = ControlAirePlaneo;
}

void AHistoriaCharacter::PararPlaneo()
{
	if (!bPlaneando)
	{
		return;
	}
	bPlaneando = false;
	UCharacterMovementComponent* Movimiento = GetCharacterMovement();
	Movimiento->GravityScale = GravedadNormal;
	Movimiento->AirControl = ControlAireNormal;
}

void AHistoriaCharacter::Landed(const FHitResult& Hit)
{
	Super::Landed(Hit);
	PararPlaneo();
}

void AHistoriaCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	ActualizarAgua(DeltaSeconds);
	ActualizarCamaraAgua(DeltaSeconds);
	ActualizarPies(DeltaSeconds);
	ActualizarPosturaNado(DeltaSeconds);
	ActualizarCuesta(DeltaSeconds);
	ActualizarAgachado();

	if (bVolando && (bSubiendo != bBajando))
	{
		AddMovementInput(FVector::UpVector, bSubiendo ? 1.f : -1.f);
	}

	if (bPlaneando)
	{
		// Limita la velocidad de caida para que el planeo sea suave.
		UCharacterMovementComponent* Movimiento = GetCharacterMovement();
		const double CaidaMaxima = -static_cast<double>(VelocidadCaidaPlaneo);
		if (Movimiento->Velocity.Z < CaidaMaxima)
		{
			Movimiento->Velocity.Z = CaidaMaxima;
		}
	}
}

void AHistoriaCharacter::ActualizarCuesta(float DeltaSeconds)
{
	EsperaSaltoCuesta = FMath::Max(0.f, EsperaSaltoCuesta - DeltaSeconds);
	UCharacterMovementComponent* Movimiento = GetCharacterMovement();
	const bool bAntes = bEnCuesta;
	bEnCuesta = false;
	if (Movimiento->IsFalling() && !bVolando && !bNadando && !bPlaneando)
	{
		// Mira justo debajo de los pies: si hay una cuesta demasiado empinada para andar, esta resbalando
		const UCapsuleComponent* Capsula = GetCapsuleComponent();
		const float Radio = Capsula->GetScaledCapsuleRadius();
		const float MediaAltura = Capsula->GetScaledCapsuleHalfHeight();
		const FVector Inicio = GetActorLocation();
		const FVector Fin = Inicio - FVector(0.0, 0.0, MediaAltura - Radio + 30.0);
		FCollisionQueryParams Params(SCENE_QUERY_STAT(HistoriaCuesta), false, this);
		FHitResult Golpe;
		if (GetWorld()->SweepSingleByChannel(Golpe, Inicio, Fin, FQuat::Identity, ECC_Pawn,
			FCollisionShape::MakeSphere(Radio * 0.95f), Params))
		{
			const FVector N = Golpe.ImpactNormal;
			// Entre "demasiado empinada para andar" y "pared casi vertical"
			if (N.Z < Movimiento->GetWalkableFloorZ() && N.Z > 0.25)
			{
				bEnCuesta = true;
				NormalCuesta = N;
				FVector V = Movimiento->Velocity;
				// Frena lo que va cuesta abajo (en horizontal y en vertical): resbala, pero sin embalarse
				const FVector Abajo = FVector(N.X, N.Y, 0.0).GetSafeNormal();
				const double HaciaAbajo = FVector::DotProduct(FVector(V.X, V.Y, 0.0), Abajo);
				const double Limite = VelocidadResbalar;
				if (HaciaAbajo > Limite)
				{
					V -= Abajo * (HaciaAbajo - Limite) * FMath::Min(1.0, 8.0 * DeltaSeconds);
				}
				if (V.Z < -Limite)
				{
					V.Z = FMath::FInterpTo(V.Z, -Limite, DeltaSeconds, 8.0);
				}
				Movimiento->Velocity = V;
			}
		}
	}
	if (bEnCuesta != bAntes && !bPlaneando)
	{
		// En la cuesta se puede dirigir el resbalon (rodear la roca o apartarse)
		Movimiento->AirControl = bEnCuesta ? 0.9f : ControlAireNormal;
	}
}
