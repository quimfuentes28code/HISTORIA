#include "HistoriaHUD.h"

#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/World.h"
#include "Engine/Texture2D.h"
#include "HistoriaCharacter.h"
#include "HistoriaGameState.h"
#include "LugarDescubrible.h"
#include "UObject/ConstructorHelpers.h"

AHistoriaHUD::AHistoriaHUD()
{
	static ConstructorHelpers::FObjectFinder<UTexture2D> Mapa(TEXT("/Game/GranContinente/Texturas/T_GranContinente_MapaPintado.T_GranContinente_MapaPintado"));
	if (Mapa.Succeeded())
	{
		TexturaMapa = Mapa.Object;
	}
}

void AHistoriaHUD::DrawHUD()
{
	Super::DrawHUD();

	if (!Canvas || !GEngine)
	{
		return;
	}

	const AHistoriaGameState* Estado = GetWorld()->GetGameState<AHistoriaGameState>();
	if (!Estado)
	{
		return;
	}

	UFont* Fuente = GEngine->GetLargeFont();

	// Contador arriba a la izquierda.
	const FString Contador = FString::Printf(TEXT("Lugares descubiertos: %d / %d"),
		Estado->GetLugaresDescubiertos(), Estado->GetTotalLugares());
	DrawText(Contador, FLinearColor::Black, 32.f + 2.f, 32.f + 2.f, Fuente, 1.2f);
	DrawText(Contador, FLinearColor::White, 32.f, 32.f, Fuente, 1.2f);

	// Ayuda de teclas abajo a la izquierda.
	const AHistoriaCharacter* Personaje = Cast<AHistoriaCharacter>(GetOwningPawn());
	const FString Ayuda = (Personaje && Personaje->EstaVolando())
		? TEXT("VOLANDO  -  V: dejar de volar   Espacio: subir   Ctrl: bajar   Shift: muy rapido   M: mapa")
		: TEXT("V: volar   M: mapa");
	DrawText(Ayuda, FLinearColor::Black, 33.f, Canvas->SizeY - 47.f, Fuente, 1.f);
	DrawText(Ayuda, FLinearColor(1.f, 1.f, 1.f, 0.85f), 32.f, Canvas->SizeY - 48.f, Fuente, 1.f);

	if (Personaje && Personaje->MapaAbierto())
	{
		DibujarMapa();
	}

	// Aviso centrado durante unos segundos.
	const double Transcurrido = GetWorld()->GetTimeSeconds() - Estado->MomentoUltimoDescubierto;
	if (Transcurrido >= 0.0 && Transcurrido < DuracionAviso)
	{
		// ¡ = signo de exclamacion de apertura (se evita escribir acentos directamente en C++).
		const FString Aviso = FString::Printf(TEXT("¡Has descubierto: %s!"), *Estado->UltimoDescubierto.ToString());
		const float Escala = 2.f;
		float Ancho = 0.f;
		float Alto = 0.f;
		GetTextSize(Aviso, Ancho, Alto, Fuente, Escala);
		const float X = (Canvas->SizeX - Ancho) * 0.5f;
		const float Y = Canvas->SizeY * 0.2f;
		const float Alfa = static_cast<float>(FMath::Clamp((DuracionAviso - Transcurrido) / 1.0, 0.0, 1.0));
		DrawText(Aviso, FLinearColor(0.f, 0.f, 0.f, Alfa), X + 3.f, Y + 3.f, Fuente, Escala);
		DrawText(Aviso, FLinearColor(1.f, 0.85f, 0.4f, Alfa), X, Y, Fuente, Escala);
	}
}

void AHistoriaHUD::DibujarMapa()
{
	if (!TexturaMapa)
	{
		return;
	}
	TexturaMapa->SetForceMipLevelsToBeResident(5.f);

	// El mapa ocupa el 90 % de la pantalla, sin deformarse.
	const double Proporcion = TamanoMapa.X / TamanoMapa.Y;
	double Alto = Canvas->SizeY * 0.9;
	double Ancho = Alto * Proporcion;
	if (Ancho > Canvas->SizeX * 0.95)
	{
		Ancho = Canvas->SizeX * 0.95;
		Alto = Ancho / Proporcion;
	}
	const double X0 = (Canvas->SizeX - Ancho) * 0.5;
	const double Y0 = (Canvas->SizeY - Alto) * 0.5;

	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.6f), 0.f, 0.f, Canvas->SizeX, Canvas->SizeY);
	DrawTexture(TexturaMapa, X0, Y0, Ancho, Alto, 0.f, 0.f, 1.f, 1.f);

	auto APantalla = [&](const FVector& P)
	{
		const double U = (P.X - EsquinaMapa.X) / TamanoMapa.X;
		const double V = (P.Y - EsquinaMapa.Y) / TamanoMapa.Y;
		return FVector2D(X0 + U * Ancho, Y0 + V * Alto);
	};

	UFont* Fuente = GEngine->GetSmallFont();
	if (const AHistoriaGameState* Estado = GetWorld()->GetGameState<AHistoriaGameState>())
	{
		for (const TWeakObjectPtr<ALugarDescubrible>& Lugar : Estado->GetLugares())
		{
			if (!Lugar.IsValid())
			{
				continue;
			}
			const FVector2D P = APantalla(Lugar->GetActorLocation());
			const bool bVisto = Lugar->EstaDescubierto();
			const FLinearColor Color = bVisto ? FLinearColor(1.f, 0.85f, 0.2f) : FLinearColor(0.85f, 0.85f, 0.85f, 0.8f);
			DrawRect(FLinearColor::Black, P.X - 5.f, P.Y - 5.f, 10.f, 10.f);
			DrawRect(Color, P.X - 4.f, P.Y - 4.f, 8.f, 8.f);
			const FString Texto = bVisto ? Lugar->Nombre.ToString() : FString(TEXT("?"));
			DrawText(Texto, FLinearColor::Black, P.X + 8.f, P.Y - 7.f, Fuente, 1.f);
			DrawText(Texto, Color, P.X + 7.f, P.Y - 8.f, Fuente, 1.f);
		}
	}

	// El jugador: punto rojo con una raya hacia donde mira la camara.
	if (const APawn* Jugador = GetOwningPawn())
	{
		const FVector2D P = APantalla(Jugador->GetActorLocation());
		const double Giro = FMath::DegreesToRadians(GetOwningPlayerController()->GetControlRotation().Yaw);
		const FVector2D Punta = P + FVector2D(FMath::Cos(Giro), FMath::Sin(Giro)) * 22.0;
		DrawLine(P.X, P.Y, Punta.X, Punta.Y, FLinearColor::Black, 5.f);
		DrawLine(P.X, P.Y, Punta.X, Punta.Y, FLinearColor::Red, 3.f);
		DrawRect(FLinearColor::Black, P.X - 7.f, P.Y - 7.f, 14.f, 14.f);
		DrawRect(FLinearColor::Red, P.X - 5.f, P.Y - 5.f, 10.f, 10.f);
	}
	DrawText(TEXT("M: cerrar el mapa"), FLinearColor::White, X0 + 10.f, Y0 + 10.f, GEngine->GetLargeFont(), 1.f);
}
