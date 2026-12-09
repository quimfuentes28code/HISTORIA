#include "PruebaRecorrido.h"

#include "Dom/JsonObject.h"
#include "DynamicRHI.h"
#include "Engine/Level.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformMemory.h"
#include "HAL/PlatformTime.h"
#include "Kismet/KismetSystemLibrary.h"
#include "LandscapeProxy.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "RenderTimer.h"
#include "RHIStats.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UnrealClient.h"

bool UPruebaRecorrido::ShouldCreateSubsystem(UObject* Outer) const
{
	FString Archivo;
	const UWorld* Mundo = Cast<UWorld>(Outer);
	return Mundo && Mundo->IsGameWorld() && FParse::Value(FCommandLine::Get(), TEXT("HistoriaRecorrido="), Archivo)
		&& Super::ShouldCreateSubsystem(Outer);
}

TStatId UPruebaRecorrido::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UPruebaRecorrido, STATGROUP_Tickables);
}

void UPruebaRecorrido::OnWorldBeginPlay(UWorld& Mundo)
{
	Super::OnWorldBeginPlay(Mundo);
	FString Archivo, Texto;
	FParse::Value(FCommandLine::Get(), TEXT("HistoriaRecorrido="), Archivo);
	TSharedPtr<FJsonObject> Json;
	if (!FFileHelper::LoadFileToString(Texto, *Archivo) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Texto), Json) || !Json)
	{
		UE_LOG(LogTemp, Error, TEXT("Recorrido: no puedo leer %s"), *Archivo);
		return;
	}
	Espera = float(Json->GetNumberField(TEXT("espera")));
	Medida = float(Json->GetNumberField(TEXT("medida")));
	Carpeta = Json->GetStringField(TEXT("salida"));
	for (const TSharedPtr<FJsonValue>& V : Json->GetArrayField(TEXT("puntos")))
	{
		const TSharedPtr<FJsonObject> O = V->AsObject();
		FPunto P;
		P.Nombre = O->GetStringField(TEXT("nombre"));
		P.Pos = FVector(O->GetNumberField(TEXT("x")), O->GetNumberField(TEXT("y")), O->GetNumberField(TEXT("z")));
		P.Giro = float(O->GetNumberField(TEXT("giro")));
		P.Cabeceo = float(O->GetNumberField(TEXT("cabeceo")));
		P.Velocidad = float(O->GetNumberField(TEXT("velocidad")));
		P.bAire = O->GetBoolField(TEXT("aire"));
		Puntos.Add(P);
	}
	Filas = TEXT("punto,t,ms,juego,dibujo,rhi,gpu,llamadas,triangulos,ram_mb,actores\n");
}

double UPruebaRecorrido::Suelo(double X, double Y, double ZSiNo) const
{
	TArray<FHitResult> Golpes;
	GetWorld()->LineTraceMultiByObjectType(Golpes, FVector(X, Y, 500000.0), FVector(X, Y, -100000.0),
		FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionQueryParams(SCENE_QUERY_STAT(Recorrido), false));
	for (const FHitResult& G : Golpes)
	{
		if (Cast<ALandscapeProxy>(G.GetActor()))
		{
			return G.ImpactPoint.Z;
		}
	}
	return ZSiNo;
}

void UPruebaRecorrido::Empezar(const FPunto& P)
{
	APlayerController* Pc = GetWorld()->GetFirstPlayerController();
	ACharacter* Yo = Pc ? Cast<ACharacter>(Pc->GetPawn()) : nullptr;
	if (Yo)
	{
		Yo->GetCharacterMovement()->StopMovementImmediately();
		Yo->GetCharacterMovement()->SetMovementMode(MOVE_Flying);
		Yo->SetActorLocation(P.Pos, false, nullptr, ETeleportType::TeleportPhysics);
		Pc->SetControlRotation(FRotator(P.Cabeceo, P.Giro, 0.f));
	}
	Tiempo = 0.f;
	bFoto = false;
}

void UPruebaRecorrido::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const double Ahora = FPlatformTime::Seconds();
	const double Ms = (Ahora - Ultimo) * 1000.0;
	Ultimo = Ahora;
	APlayerController* Pc = GetWorld()->GetFirstPlayerController();
	ACharacter* Yo = Pc ? Cast<ACharacter>(Pc->GetPawn()) : nullptr;
	if (!Yo || Puntos.Num() == 0 || bFin)
	{
		return;
	}
	if (Indice < 0)
	{
		Indice = 0;
		Empezar(Puntos[0]);
		return;
	}
	const FPunto& P = Puntos[Indice];
	Tiempo += float(Ms / 1000.0);
	const float Andado = FMath::Max(0.f, Tiempo - Espera - 2.f);
	const FVector Dir = FRotator(0.f, P.Giro, 0.f).Vector();
	FVector Pos = P.Pos + Dir * double(Andado * P.Velocidad);
	if (!P.bAire)
	{
		const double Alto = Yo->GetSimpleCollisionHalfHeight() + 5.0;
		const double Z = Suelo(Pos.X, Pos.Y, Pos.Z - Alto) + Alto;
		const double Antes = Yo->GetActorLocation().Z;
		Pos.Z = Andado > 0.f ? FMath::FInterpTo(Antes, Z, double(DeltaTime), 12.0) : Z;
	}
	Yo->SetActorLocation(Pos, false, nullptr, ETeleportType::TeleportPhysics);
	Yo->GetCharacterMovement()->Velocity = FVector::ZeroVector;

	if (!bFoto && Tiempo > Espera)
	{
		bFoto = true;
		FScreenshotRequest::RequestScreenshot(Carpeta / (P.Nombre + TEXT(".png")), false, false);
	}
	if (Andado > 0.f)
	{
		Filas += FString::Printf(TEXT("%s,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%d,%d,%.0f,%d\n"), *P.Nombre, Andado, Ms,
			FPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(GRenderThreadTime),
			FPlatformTime::ToMilliseconds(GRHIThreadTime), FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()),
			GNumDrawCallsRHI[0], GNumPrimitivesDrawnRHI[0], double(FPlatformMemory::GetStats().UsedPhysical) / 1048576.0,
			GetWorld()->GetActorCount());
	}
	if (Andado >= Medida)
	{
		FFileHelper::SaveStringToFile(Filas, *(Carpeta / TEXT("fotogramas.csv")));
		if (++Indice >= Puntos.Num())
		{
			bFin = true;
			UKismetSystemLibrary::QuitGame(this, nullptr, EQuitPreference::Quit, false);
			return;
		}
		Empezar(Puntos[Indice]);
	}
}
