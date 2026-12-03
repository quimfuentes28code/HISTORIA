#include "HistoriaCharacter.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Animation/AnimInstance.h"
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

AHistoriaCharacter::AHistoriaCharacter()
{
	PrimaryActorTick.bCanEverTick = true;

	GetCapsuleComponent()->InitCapsuleSize(42.f, 96.f);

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
	static ConstructorHelpers::FClassFinder<UAnimInstance> AnimacionesAvatar(TEXT("/Game/Personajes/ElCreadorMK/Anims/ABP_Unarmed"));
	if (MallaAvatar.Succeeded() && AnimacionesAvatar.Succeeded())
	{
		Cuerpo->SetSkeletalMesh(MallaAvatar.Object);
		Cuerpo->SetAnimInstanceClass(AnimacionesAvatar.Class);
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
	GravedadNormal = Movimiento->GravityScale;
	ControlAireNormal = Movimiento->AirControl;
	BrazoCamara->TargetArmLength = DistanciaCamara;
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
	if (GetCharacterMovement()->IsFalling())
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

void AHistoriaCharacter::EmpezarCorrer()
{
	bCorriendo = true;
	GetCharacterMovement()->MaxWalkSpeed = VelocidadCorrer;
	GetCharacterMovement()->MaxFlySpeed = VelocidadVueloRapido;
}

void AHistoriaCharacter::PararCorrer()
{
	bCorriendo = false;
	GetCharacterMovement()->MaxWalkSpeed = VelocidadAndar;
	GetCharacterMovement()->MaxFlySpeed = VelocidadVuelo;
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
