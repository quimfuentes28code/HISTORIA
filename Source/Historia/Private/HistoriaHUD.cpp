#include "HistoriaHUD.h"

#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/World.h"
#include "HistoriaGameState.h"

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
