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

	static ConstructorHelpers::FObjectFinder<UTexture2D> Rosa(TEXT("/Game/UI/Brujula/T_Brujula_Rosa.T_Brujula_Rosa"));
	static ConstructorHelpers::FObjectFinder<UTexture2D> Bisel(TEXT("/Game/UI/Brujula/T_Brujula_Bisel.T_Brujula_Bisel"));
	static ConstructorHelpers::FObjectFinder<UTexture2D> Cartela(TEXT("/Game/UI/Brujula/T_Brujula_Cartela.T_Brujula_Cartela"));
	static ConstructorHelpers::FObjectFinder<UTexture2D> LetraN(TEXT("/Game/UI/Brujula/T_Brujula_Letra_N.T_Brujula_Letra_N"));
	static ConstructorHelpers::FObjectFinder<UTexture2D> LetraE(TEXT("/Game/UI/Brujula/T_Brujula_Letra_E.T_Brujula_Letra_E"));
	static ConstructorHelpers::FObjectFinder<UTexture2D> LetraS(TEXT("/Game/UI/Brujula/T_Brujula_Letra_S.T_Brujula_Letra_S"));
	static ConstructorHelpers::FObjectFinder<UTexture2D> LetraO(TEXT("/Game/UI/Brujula/T_Brujula_Letra_O.T_Brujula_Letra_O"));
	TexturaRosa = Rosa.Object;
	TexturaBisel = Bisel.Object;
	TexturaCartela = Cartela.Object;
	TexturasLetras = {LetraN.Object, LetraE.Object, LetraS.Object, LetraO.Object};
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
	else
	{
		DibujarBrujula();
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

void AHistoriaHUD::DibujarBrujula()
{
	const APlayerController* Control = GetOwningPlayerController();
	if (!Control || !TexturaRosa || !TexturaBisel || TexturasLetras.Num() < 4)
	{
		return;
	}

	// En el mapa, +X es el este y +Y el sur (el norte queda arriba en el mapa de la tecla M).
	// El giro (yaw) de la camara: 0 = mira al este, 90 = al sur, -90 = al norte, 180 = al oeste.
	const double GiroCamara = Control->GetControlRotation().Yaw;
	const float D = 2.f * RadioBrujula;
	const float X0 = Canvas->SizeX - MargenBrujula - D;
	const float Y0 = MargenBrujula;
	const FVector2D Centro(X0 + D * 0.5f, Y0 + D * 0.5f);
	const FVector2D Pivote(0.5, 0.5);

	// 1. Esfera de pergamino con la rosa de los vientos: gira para que su N apunte al norte del mundo.
	//    (En el lienzo, un giro positivo va en el sentido de las agujas del reloj.)
	const float GiroRosa = static_cast<float>(-90.0 - GiroCamara);
	DrawTexture(TexturaRosa, X0, Y0, D, D, 0.f, 0.f, 1.f, 1.f, FLinearColor::White, BLEND_Translucent, 1.f, false, GiroRosa, Pivote);

	// 2. Letras siempre derechas, en su sitio alrededor de la esfera (O = oeste).
	const double Rumbos[4] = {-90.0, 0.0, 90.0, 180.0};
	const float TamLetra = D * 0.17f;
	for (int32 I = 0; I < 4; ++I)
	{
		if (!TexturasLetras[I])
		{
			continue;
		}
		const double Relativo = FMath::DegreesToRadians(Rumbos[I] - GiroCamara);
		const FVector2D P = Centro + FVector2D(FMath::Sin(Relativo), -FMath::Cos(Relativo)) * (D * 0.305f);
		DrawTexture(TexturasLetras[I], P.X - TamLetra * 0.5f, P.Y - TamLetra * 0.5f, TamLetra, TamLetra, 0.f, 0.f, 1.f, 1.f);
	}

	// 3. Aro de laton fijo, con la gema que marca hacia donde miras y el brillo del cristal.
	DrawTexture(TexturaBisel, X0, Y0, D, D, 0.f, 0.f, 1.f, 1.f);

	// 4. Cartela de pergamino con la direccion (N, NE, E, SE, S, SO, O, NO), escrita con las mismas letras.
	if (!TexturaCartela)
	{
		return;
	}
	const float YCartela = Y0 + D + 2.f;
	const float AltoCartela = D * 0.25f;
	DrawTexture(TexturaCartela, X0, YCartela, D, AltoCartela, 0.f, 0.f, 1.f, 1.f);

	// Indices de letra: 0 = N, 1 = E, 2 = S, 3 = O.
	static const TArray<TArray<int32>> Direcciones = {{0}, {0, 1}, {1}, {2, 1}, {2}, {2, 3}, {3}, {0, 3}};
	const double DesdeNorte = FMath::Fmod(GiroCamara + 90.0 + 360.0 * 4.0, 360.0);
	const TArray<int32>& Letras = Direcciones[FMath::RoundToInt(DesdeNorte / 45.0) % 8];
	const float Tam = D * 0.15f;
	const float Paso = Tam * 0.8f;
	const float XInicio = Centro.X - Paso * Letras.Num() * 0.5f - Tam * 0.1f;
	for (int32 I = 0; I < Letras.Num(); ++I)
	{
		if (UTexture2D* Letra = TexturasLetras[Letras[I]])
		{
			DrawTexture(Letra, XInicio + I * Paso, YCartela + AltoCartela * 0.5f - Tam * 0.5f, Tam, Tam, 0.f, 0.f, 1.f, 1.f);
		}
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
