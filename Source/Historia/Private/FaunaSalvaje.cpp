#include "FaunaSalvaje.h"

#include "AmbienteNatural.h"
#include "AnimFauna.h"
#include "Animation/AnimSequenceBase.h"
#include "Camera/PlayerCameraManager.h"
#include "ClimaMundo.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/AssetManager.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StreamableManager.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "LandscapeProxy.h"
#include "MapaNaturaleza.h"
#include "Materials/MaterialInterface.h"

static TAutoConsoleVariable<int32> CVarMaximo(TEXT("historia.FaunaMaxima"), 40,
	TEXT("Numero maximo de animales a la vez (0 = sin animales)"), ECVF_Scalability);
static TAutoConsoleVariable<int32> CVarVer(TEXT("historia.FaunaVer"), 0, TEXT("1 = escribe en el registro que animales hay cerca"));

namespace
{
	constexpr double Cuadro = 30000.0;
	constexpr double AlturaVuelo = 2200.0;

	bool EsAve(const FEspecieAnimal& E)
	{
		return E.Tipo == ETipoAnimal::Ave || E.Tipo == ETipoAnimal::Rapaz;
	}

	UAnimSequenceBase* Una(const TArray<TSoftObjectPtr<UAnimSequenceBase>>& L)
	{
		return L.Num() ? L[FMath::RandRange(0, L.Num() - 1)].Get() : nullptr;
	}
}

AFaunaSalvaje::AFaunaSalvaje()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
	RootComponent->SetMobility(EComponentMobility::Movable);
}

void AFaunaSalvaje::BeginPlay()
{
	Super::BeginPlay();
	Mapa = GetWorld()->GetSubsystem<UMapaNaturaleza>();
	Clima = AClimaMundo::Obtener(GetWorld());
	if (!Datos || !Mapa.IsValid() || !Mapa->HayMapa())
	{
		UE_LOG(LogTemp, Warning, TEXT("FaunaSalvaje: sin DA_Fauna o sin mapa de naturaleza; no hay animales"));
		SetActorTickEnabled(false);
		return;
	}
	Cargadas.SetNum(Datos->Especies.Num());
}

bool AFaunaSalvaje::Lista(int32 Especie)
{
	FCargada& C = Cargadas[Especie];
	if (C.bLista || C.bFalta)
	{
		return C.bLista;
	}
	const FEspecieAnimal& E = Datos->Especies[Especie];
	if (!C.Carga.IsValid())
	{
		TArray<FSoftObjectPath> Rutas;
		auto Pon = [&Rutas](const FSoftObjectPath& R) { if (R.IsValid()) { Rutas.Add(R); } };
		Pon(E.Malla.ToSoftObjectPath());
		Pon(E.Material.ToSoftObjectPath());
		for (const auto& A : E.Quieto) { Pon(A.ToSoftObjectPath()); }
		for (const auto& A : E.Comer) { Pon(A.ToSoftObjectPath()); }
		for (const TSoftObjectPtr<UAnimSequenceBase>* A : {&E.Andar, &E.Correr, &E.Tumbarse, &E.Tumbado, &E.Dormido, &E.Levantarse, &E.Llamada, &E.Volar, &E.Planear})
		{
			Pon(A->ToSoftObjectPath());
		}
		C.Carga = UAssetManager::GetStreamableManager().RequestAsyncLoad(Rutas);
		return false;
	}
	if (C.Carga->HasLoadCompleted())
	{
		C.bLista = E.Malla.Get() != nullptr;
		C.bFalta = !C.bLista;
		if (C.bFalta)
		{
			UE_LOG(LogTemp, Warning, TEXT("FaunaSalvaje: falta el modelo de %s (pack de Fab sin instalar)"), *E.Nombre.ToString());
		}
	}
	return C.bLista;
}

float AFaunaSalvaje::Actividad(const FEspecieAnimal& E) const
{
	if (!Clima.IsValid())
	{
		return 1.f;
	}
	const float H = Clima->Hora;
	const float Noche = Clima->Noche;
	const float Crepusculo = FMath::Clamp(1.4f - FMath::Min(FMath::Abs(H - 6.5f), FMath::Abs(H - 18.5f)) / 2.5f, 0.f, 1.f);
	float A = 1.f;
	switch (E.Habito)
	{
	case EHabito::Diurno: A = 1.f - Noche; break;
	case EHabito::Nocturno: A = FMath::Max(Noche, Crepusculo * 0.6f); break;
	case EHabito::Crepuscular: A = FMath::Max3(Crepusculo, 0.55f * (1.f - Noche), 0.35f); break;
	default: break;
	}
	return Clima->EsMalTiempo() ? A * 0.35f : A;
}

bool AFaunaSalvaje::Habitable(const FEspecieAnimal& E, const FVector2D& Donde, FVector& OutSuelo, FVector& OutNormal) const
{
	const FMuestraNaturaleza M = Mapa->Muestra(Donde.X, Donde.Y);
	if (M.Protegido > 0.15f || !Mapa->Suelo(Donde.X, Donde.Y, OutSuelo, OutNormal))
	{
		return false;
	}
	if (E.Tipo == ETipoAnimal::Pez)
	{
		return OutSuelo.Z < UMapaNaturaleza::NivelAgua - 170.0;
	}
	if (E.Tipo == ETipoAnimal::Rapaz)
	{
		return true;
	}
	return M.A != 0 && OutSuelo.Z > UMapaNaturaleza::NivelAgua + (E.Tipo == ETipoAnimal::Reptil ? 5.0 : 60.0) && OutNormal.Z > 0.84;
}

void AFaunaSalvaje::CrearCuadro(const FIntPoint& C)
{
	TArray<FGrupo>& Grupos = Cuadros.Add(C);
	FRandomStream Azar(int32(HashCombine(GetTypeHash(C), 90210u)));
	const FVector2D Centro((C.X + 0.5) * Cuadro, (C.Y + 0.5) * Cuadro);
	const double Km2 = FMath::Square(Cuadro / 100000.0);
	for (int32 i = 0; i < Datos->Especies.Num(); ++i)
	{
		const FEspecieAnimal& E = Datos->Especies[i];
		const FVector2D Donde = Centro + FVector2D(Azar.FRandRange(-0.45, 0.45), Azar.FRandRange(-0.45, 0.45)) * Cuadro;
		const float Tirada = Azar.FRand();
		const int32 Cuantos = Azar.RandRange(E.GrupoMin, FMath::Max(E.GrupoMin, E.GrupoMax));
		const int32 Semilla = Azar.RandHelper(1 << 30);
		if (E.Biomas.Num() == 0)
		{
			continue;                     // solo sale como jefe de otro grupo
		}
		const FMuestraNaturaleza M = Mapa->Muestra(Donde.X, Donde.Y);
		float Esperado = E.Tipo == ETipoAnimal::Pez ? FMath::Max(M.Valor(E.Biomas), M.A == 0 || M.Agua > 0.9f ? 4.f : 0.f) : M.Valor(E.Biomas);
		Esperado *= float(Km2) * FMath::Lerp(1.f, FMath::Clamp((M.Agua - 0.4f) * 2.f, 0.f, 1.f), E.Orilla);
		if (Tirada >= Esperado || M.Protegido > 0.1f)
		{
			continue;
		}
		FGrupo G;
		G.Especie = i;
		G.Cuantos = Cuantos;
		G.Semilla = uint32(Semilla);
		G.Centro = FVector(Donde, 0.0);
		G.Hambre = Azar.FRandRange(20.f, 120.f);
		G.Mudanza = Azar.FRandRange(30.f, 120.f);
		Grupos.Add(MoveTemp(G));
	}
}

USkeletalMeshComponent* AFaunaSalvaje::Pedir(int32 Especie)
{
	const FEspecieAnimal& E = Datos->Especies[Especie];
	if (TArray<USkeletalMeshComponent*>* L = Libres.Find(Especie))
	{
		if (L->Num())
		{
			USkeletalMeshComponent* C = L->Pop();
			C->SetVisibility(true);
			C->SetComponentTickEnabled(true);
			return C;
		}
	}
	USkeletalMeshComponent* C = NewObject<USkeletalMeshComponent>(this);
	C->SetMobility(EComponentMobility::Movable);
	C->SetUsingAbsoluteLocation(true);
	C->SetUsingAbsoluteRotation(true);
	C->SetUsingAbsoluteScale(true);
	C->SetSkeletalMesh(E.Malla.Get());
	C->SetAnimInstanceClass(UAnimFauna::StaticClass());
	if (UMaterialInterface* M = E.Material.Get())
	{
		for (int32 i = 0; i < C->GetNumMaterials(); ++i)
		{
			C->SetMaterial(i, M);
		}
	}
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetGenerateOverlapEvents(false);
	C->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
	C->bEnableUpdateRateOptimizations = true;
	C->bAffectDistanceFieldLighting = false;
	C->bComponentUseFixedSkelBounds = true;
	C->SetCanEverAffectNavigation(false);
	C->SetCullDistance(E.Tipo == ETipoAnimal::Ave || E.Tipo == ETipoAnimal::Pez ? 32000.f : 45000.f);
	C->SetupAttachment(RootComponent);
	C->RegisterComponent();
	Cuerpos.Add(C);
	return C;
}

void AFaunaSalvaje::Devolver(FAnimal& A)
{
	if (A.Cuerpo)
	{
		A.Cuerpo->SetVisibility(false);
		A.Cuerpo->SetComponentTickEnabled(false);
		Libres.FindOrAdd(A.Especie).Add(A.Cuerpo);
		--Vivos;
	}
	if (A.Choque)
	{
		A.Choque->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		ChoquesLibres.Add(A.Choque);
	}
	A.Cuerpo = nullptr;
	A.Anim = nullptr;
	A.Choque = nullptr;
}

bool AFaunaSalvaje::Activar(FGrupo& G, const FVector& Jugador, bool bYa)
{
	const FEspecieAnimal& E = Datos->Especies[G.Especie];
	int32 Jefe = INDEX_NONE;
	for (int32 i = 0; i < Datos->Especies.Num() && !E.Jefe.IsNone(); ++i)
	{
		if (Datos->Especies[i].Nombre == E.Jefe)
		{
			Jefe = i;
		}
	}
	if (!Lista(G.Especie) || (Jefe != INDEX_NONE && !Lista(Jefe) && !Cargadas[Jefe].bFalta))
	{
		return false;
	}
	FVector Suelo, Normal;
	if (!Habitable(E, FVector2D(G.Centro), Suelo, Normal))
	{
		// El sitio no vale (agua, cuesta): se prueba alrededor
		bool bBien = false;
		for (int32 i = 0; i < 8 && !bBien; ++i)
		{
			const FVector2D Otro = FVector2D(G.Centro) + FMath::RandPointInCircle(6000.f);
			bBien = Habitable(E, Otro, Suelo, Normal);
		}
		if (!bBien)
		{
			G.Desde = GetWorld()->GetTimeSeconds() + 60.0;
			return false;
		}
	}
	// Nunca a la vista de cerca: o lejos, o detras de la camara
	const FVector Dif = Suelo - Jugador;
	const double Dist = Dif.Size2D();
	const APlayerCameraManager* Cam = GetWorld()->GetFirstPlayerController()->PlayerCameraManager;
	const bool bDelante = FVector::DotProduct(Dif.GetSafeNormal(), Cam->GetCameraRotation().Vector()) > 0.35;
	const bool bVuela = E.Tipo == ETipoAnimal::Rapaz;
	const double Minimo = bYa ? 3500.0 : (E.Tipo == ETipoAnimal::Pez ? 2500.0 : bDelante ? (E.Tipo == ETipoAnimal::Ave ? 15000.0 : 21000.0) : 9000.0);
	if (!bVuela && Dist < Minimo)
	{
		return false;
	}
	G.Centro = Suelo;
	G.bActivo = true;
	G.Miedo = G.Vigila = G.Cansancio = 0.f;
	G.Presa = INDEX_NONE;
	FRandomStream Azar(int32(G.Semilla));
	G.Animales.Reset();
	for (int32 i = 0; i < G.Cuantos; ++i)
	{
		FAnimal A;
		A.Especie = i == 0 && Jefe != INDEX_NONE && Cargadas[Jefe].bLista ? Jefe : G.Especie;
		const FEspecieAnimal& Ea = Datos->Especies[A.Especie];
		const float Radio = FMath::Max(Ea.Cuerpo * 5.f, 260.f) * FMath::Sqrt(float(G.Cuantos));
		FVector P = Suelo, N = Normal;
		for (int32 k = 0; k < 5; ++k)
		{
			FVector P1, N1;
			const double Ang = Azar.FRandRange(0.0, 2.0 * PI), R = Radio * FMath::Sqrt(Azar.FRand());
			if (Habitable(Ea, FVector2D(Suelo.X + R * FMath::Cos(Ang), Suelo.Y + R * FMath::Sin(Ang)), P1, N1))
			{
				P = P1;
				N = N1;
				break;
			}
		}
		A.Escala = Ea.Escala * Azar.FRandRange(1.f - Ea.Variacion, 1.f + Ea.Variacion);
		A.Ritmo = Azar.FRandRange(0.9f, 1.1f);
		A.Giro = A.GiroQuerido = Azar.FRandRange(-180.f, 180.f);
		A.Pos = P;
		A.SueloZ = P.Z;
		A.Normal = N;
		A.Pendiente = Azar.FRand() * 0.2f;
		if (Ea.Tipo == ETipoAnimal::Rapaz)
		{
			A.Pos.Z += Azar.FRandRange(5000.f, 9000.f);
			A.Vel3 = FRotator(0.f, A.Giro, 0.f).Vector() * Ea.VelCorrer;
		}
		else if (Ea.Tipo == ETipoAnimal::Pez)
		{
			A.Pos.Z = FMath::Lerp(P.Z + 40.0, UMapaNaturaleza::NivelAgua - 60.0, Azar.FRandRange(0.2, 0.9));
		}
		A.Cuerpo = Pedir(A.Especie);
		A.Anim = Cast<UAnimFauna>(A.Cuerpo->GetAnimInstance());
		++Vivos;
		G.Animales.Add(A);
		FAnimal& Puesto = G.Animales.Last();
		Elegir(G, Puesto);
		Colocar(Puesto, 1.f);
	}
	return true;
}

void AFaunaSalvaje::Desactivar(FGrupo& G)
{
	for (FAnimal& A : G.Animales)
	{
		Devolver(A);
	}
	G.Animales.Reset();
	G.bActivo = false;
	G.Desde = GetWorld()->GetTimeSeconds() + 8.0;
}

void AFaunaSalvaje::RevisarCuadros(const FVector& Jugador)
{
	const int32 Maximo = CVarMaximo.GetValueOnGameThread();
	const double Ahora = GetWorld()->GetTimeSeconds();
	const FIntPoint Base(FMath::FloorToInt32(Jugador.X / Cuadro), FMath::FloorToInt32(Jugador.Y / Cuadro));
	struct FCandidato { FGrupo* G; double D; };
	TArray<FCandidato> Candidatos;
	for (int32 Dy = -2; Dy <= 2; ++Dy)
	{
		for (int32 Dx = -2; Dx <= 2; ++Dx)
		{
			const FIntPoint C(Base.X + Dx, Base.Y + Dy);
			if (!Cuadros.Contains(C))
			{
				CrearCuadro(C);
			}
		}
	}
	for (auto It = Cuadros.CreateIterator(); It; ++It)
	{
		const bool bLejos = FMath::Max(FMath::Abs(It.Key().X - Base.X), FMath::Abs(It.Key().Y - Base.Y)) > 6;
		for (FGrupo& G : It.Value())
		{
			const double D = FVector::Dist2D(G.Centro, Jugador);
			const double Alcance = Datos->Especies[G.Especie].Tipo == ETipoAnimal::Pez ? 0.25 : 1.0;
			if (G.bActivo && (D > Guardar * Alcance || Maximo == 0))
			{
				Desactivar(G);
			}
			else if (!G.bActivo && D < Aparecer * Alcance && Ahora > G.Desde && Actividad(Datos->Especies[G.Especie]) > 0.05f)
			{
				Candidatos.Add({&G, D});
			}
		}
		if (bLejos)
		{
			for (FGrupo& G : It.Value())
			{
				if (G.bActivo)
				{
					Desactivar(G);
				}
			}
			It.RemoveCurrent();
		}
	}
	Candidatos.Sort([](const FCandidato& A, const FCandidato& B) { return A.D < B.D; });
	const bool bYa = DesdeSalto < 12.f;
	int32 Puestos = 0;
	for (const FCandidato& C : Candidatos)
	{
		if (Vivos + C.G->Cuantos <= Maximo && Activar(*C.G, Jugador, bYa) && ++Puestos >= (bYa ? 6 : 1))
		{
			break;                        // de uno en uno, para no dar tirones
		}
	}
}

void AFaunaSalvaje::Hacer(FAnimal& A, EHacer Que, float Segundos)
{
	const FEspecieAnimal& E = Datos->Especies[A.Especie];
	A.Hacer = Que;
	A.Queda = Segundos;
	UAnimFauna* An = A.Anim;
	if (!An)
	{
		return;
	}
	const float Fase = FMath::FRandRange(0.f, 2.f);
	switch (Que)
	{
	case EHacer::Comer:
		A.VelQuerida = 0.f;
		An->Poner(E.Comer.Num() ? Una(E.Comer) : Una(E.Quieto), A.Ritmo, true, 0.5f, Fase);
		break;
	case EHacer::Tumbado:
	case EHacer::Dormido:
		A.VelQuerida = 0.f;
		if (E.Tumbarse.Get() && A.bVisto)
		{
			An->Poner(E.Tumbarse.Get(), 1.f, false, 0.4f);
		}
		else if (UAnimSequenceBase* T = Que == EHacer::Dormido && E.Dormido.Get() ? E.Dormido.Get() : E.Tumbado.Get())
		{
			An->Poner(T, A.Ritmo, true, 0.5f, Fase);
		}
		else
		{
			An->Poner(Una(E.Quieto), A.Ritmo * 0.7f, true, 0.5f, Fase);
		}
		break;
	case EHacer::Levantar:
		A.VelQuerida = 0.f;
		if (E.Levantarse.Get())
		{
			An->Poner(E.Levantarse.Get(), 1.3f, false, 0.3f);
			A.Queda = E.Levantarse->GetPlayLength() / 1.3f;
		}
		else
		{
			A.Queda = 0.f;
		}
		break;
	case EHacer::Andar:
	case EHacer::Huir:
	case EHacer::Acechar:
	case EHacer::Volar:
	case EHacer::Posarse:
		break;                            // la animacion la lleva la velocidad
	default:
		A.VelQuerida = 0.f;
		An->Poner(Una(E.Quieto), A.Ritmo, true, 0.35f, Fase);
		break;
	}
}

void AFaunaSalvaje::Elegir(FGrupo& G, FAnimal& A)
{
	const FEspecieAnimal& E = Datos->Especies[A.Especie];
	const float Activo = Actividad(E);
	if (E.Tipo == ETipoAnimal::Rapaz)
	{
		Hacer(A, EHacer::Volar, 1000.f);
		return;
	}
	if (E.Tipo == ETipoAnimal::Pez)
	{
		A.Destino = G.Centro + FVector(FMath::RandPointInCircle(900.f), 0.0);
		A.Hacer = EHacer::Andar;
		A.Queda = FMath::FRandRange(3.f, 8.f);
		A.VelQuerida = E.VelAndar * FMath::FRandRange(0.5f, 1.2f);
		return;
	}
	const bool bAcostado = A.Hacer == EHacer::Tumbado || A.Hacer == EHacer::Dormido;
	if (E.Tipo != ETipoAnimal::Ave && E.Tumbado.Get() && FMath::FRand() > FMath::Max(0.12f, Activo) * (bAcostado ? 0.5f : 0.95f))
	{
		const bool bDuerme = Activo < 0.2f;
		if (!bAcostado || (bDuerme != (A.Hacer == EHacer::Dormido)))
		{
			Hacer(A, bDuerme ? EHacer::Dormido : EHacer::Tumbado, FMath::FRandRange(25.f, 70.f));
		}
		else
		{
			A.Queda = FMath::FRandRange(25.f, 70.f);
		}
		return;
	}
	if (bAcostado)
	{
		Hacer(A, EHacer::Levantar, 2.f);
		return;
	}
	const float T = FMath::FRand();
	const double Lejos = FVector::Dist2D(A.Pos, G.Centro);
	const float Radio = FMath::Max(E.Cuerpo * 6.f, 400.f) * FMath::Sqrt(float(FMath::Max(1, G.Cuantos)));
	if (Lejos > Radio * 1.5f || T < (E.Tipo == ETipoAnimal::Depredador ? 0.5f : E.Tipo == ETipoAnimal::Reptil ? 0.08f : 0.3f))
	{
		FVector P, N;
		for (int32 i = 0; i < 4; ++i)
		{
			if (Habitable(E, FVector2D(G.Centro) + FMath::RandPointInCircle(Radio), P, N))
			{
				A.Destino = P;
				A.VelQuerida = E.VelAndar * (Lejos > Radio * 4.f ? 1.6f : 1.f);
				Hacer(A, EHacer::Andar, 30.f);
				return;
			}
		}
	}
	if (T < 0.8f && E.Comer.Num())
	{
		Hacer(A, EHacer::Comer, FMath::FRandRange(6.f, 20.f));
		return;
	}
	Hacer(A, EHacer::Quieto, FMath::FRandRange(3.f, 10.f));
	if (FMath::FRand() < 0.10f && !E.Sonido.IsEmpty() && A.bVisto)
	{
		if (AAmbienteNatural* S = AAmbienteNatural::Obtener(GetWorld()))
		{
			S->Sonar(E.Sonido, A.Pos + FVector(0.0, 0.0, 100.0), 0.6f);
			if (A.Anim && E.Llamada.Get())
			{
				A.Anim->Poner(E.Llamada.Get(), 1.f, false, 0.3f);
				A.Queda = E.Llamada->GetPlayLength();
			}
		}
	}
}

void AFaunaSalvaje::Pensar(FGrupo& G, int32 Indice, const FVector& Jugador, float VelJugador, float Dt)
{
	const FEspecieAnimal& E = Datos->Especies[G.Especie];
	const ACharacter* Yo = Cast<ACharacter>(GetWorld()->GetFirstPlayerController()->GetPawn());
	double Cerca = BIG_NUMBER;
	for (const FAnimal& A : G.Animales)
	{
		Cerca = FMath::Min(Cerca, FVector::Dist(A.Pos, Jugador));
	}
	// Ruido del jugador: agachado casi no se le oye; corriendo, mucho antes
	const float Ruido = (Yo && Yo->bIsCrouched ? 0.45f : 1.f) * FMath::GetMappedRangeValueClamped(FVector2f(0.f, 900.f), FVector2f(0.65f, 1.5f), VelJugador);
	const bool bAsusta = E.Tipo == ETipoAnimal::Herbivoro || E.Tipo == ETipoAnimal::Ave || E.Tipo == ETipoAnimal::Depredador;
	const bool bTrueno = Clima.IsValid() && GetWorld()->GetTimeSeconds() > Clima->UltimoTrueno && Clima->UltimoTrueno > TruenoOido && bAsusta;
	if (bAsusta && G.Miedo <= 0.f && (Cerca < E.Huida * Ruido || (bTrueno && FMath::FRand() < 0.25f)))
	{
		G.Miedo = E.Tipo == ETipoAnimal::Ave ? FMath::FRandRange(14.f, 26.f) : E.Tipo == ETipoAnimal::Depredador ? FMath::FRandRange(3.f, 6.f) : FMath::FRandRange(6.f, 11.f);
		G.Amenaza = Jugador;
		G.Presa = INDEX_NONE;
		for (FAnimal& A : G.Animales)
		{
			// No salen todos a la vez: cada uno reacciona con un pequeno retraso
			A.Queda = FMath::FRandRange(0.f, 0.6f);
			if (A.Hacer != EHacer::Volar)
			{
				A.Hacer = E.Tipo == ETipoAnimal::Ave ? EHacer::Volar : EHacer::Huir;
				A.Vel3 = FVector(FRotator(0.f, A.Giro, 0.f).Vector() * 120.0 + FVector(0.0, 0.0, 260.0));
			}
		}
		if (E.Tipo == ETipoAnimal::Ave)
		{
			if (AAmbienteNatural* S = AAmbienteNatural::Obtener(GetWorld()))
			{
				S->Sonar(TEXT("aleteo"), G.Centro + FVector(0.0, 0.0, 100.0), 0.8f);
			}
		}
	}
	else if (G.Miedo > 0.f)
	{
		G.Miedo -= Dt;
		if (Cerca < E.Huida * 1.6f && E.Tipo != ETipoAnimal::Ave)
		{
			G.Miedo = FMath::Max(G.Miedo, 2.5f);
			G.Amenaza = Jugador;
		}
		FVector Media = FVector::ZeroVector;
		for (const FAnimal& A : G.Animales)
		{
			Media += A.Pos / G.Animales.Num();
		}
		G.Centro = Media;
		if (G.Miedo <= 0.f)
		{
			if (E.Tipo == ETipoAnimal::Ave)
			{
				// Buscan donde posarse, lejos del jugador
				FVector P = Media, N = FVector::UpVector;
				bool bSitio = false;
				for (int32 i = 0; i < 6 && !bSitio; ++i)
				{
					const FVector2D D = FVector2D(Media) + FMath::RandPointInCircle(7000.f);
					bSitio = FVector2D::Distance(D, FVector2D(Jugador)) > E.Huida * 2.5f && Habitable(E, D, P, N);
				}
				if (!bSitio)
				{
					G.Miedo = 4.f;
				}
				else
				{
					G.Centro = P;
					for (FAnimal& A : G.Animales)
					{
						FVector P1, N1;
						A.Destino = Habitable(E, FVector2D(P) + FMath::RandPointInCircle(350.f), P1, N1) ? P1 : P;
						A.Hacer = EHacer::Posarse;
						A.Queda = 40.f;
					}
				}
			}
			else
			{
				for (FAnimal& A : G.Animales)
				{
					Hacer(A, EHacer::Vigilar, FMath::FRandRange(2.f, 6.f));
				}
			}
		}
	}
	else if (bAsusta && E.Tipo != ETipoAnimal::Ave && Cerca < E.Alerta * Ruido)
	{
		// Levantan la cabeza y le miran
		for (FAnimal& A : G.Animales)
		{
			if (A.Hacer == EHacer::Comer || A.Hacer == EHacer::Quieto || A.Hacer == EHacer::Andar)
			{
				Hacer(A, EHacer::Vigilar, FMath::FRandRange(2.5f, 7.f));
			}
			else if (A.Hacer == EHacer::Tumbado || A.Hacer == EHacer::Dormido)
			{
				Hacer(A, EHacer::Levantar, 2.f);
			}
			if (A.Hacer == EHacer::Vigilar)
			{
				A.GiroQuerido = float((Jugador - A.Pos).Rotation().Yaw);
			}
		}
	}
	else if (E.Tipo == ETipoAnimal::Gigante && Cerca < E.Huida)
	{
		for (FAnimal& A : G.Animales)
		{
			if (A.Hacer != EHacer::Andar && FVector::Dist(A.Pos, Jugador) < E.Huida)
			{
				A.Destino = A.Pos + (A.Pos - Jugador).GetSafeNormal2D() * 2500.0;
				A.VelQuerida = E.VelAndar * 1.25f;
				Hacer(A, EHacer::Andar, 14.f);
			}
		}
	}

	// Depredadores: de vez en cuando acechan al grupo de herbivoros mas cercano, que huye. Nunca lo alcanzan.
	if (E.Tipo == ETipoAnimal::Depredador && G.Miedo <= 0.f && Actividad(E) > 0.3f)
	{
		G.Hambre -= Dt;
		if (G.Hambre <= 0.f)
		{
			FGrupo* Mejor = nullptr;
			double Md = 14000.0;
			for (TPair<FIntPoint, TArray<FGrupo>>& C : Cuadros)
			{
				for (FGrupo& O : C.Value)
				{
					const double D = FVector::Dist2D(O.Centro, G.Centro);
					if (O.bActivo && Datos->Especies[O.Especie].Tipo == ETipoAnimal::Herbivoro && D < Md)
					{
						Md = D;
						Mejor = &O;
					}
				}
			}
			if (!Mejor)
			{
				G.Hambre = 25.f;
			}
			else if (G.Cansancio > 16.f)
			{
				G.Hambre = FMath::FRandRange(70.f, 160.f);
				G.Cansancio = 0.f;
				for (FAnimal& A : G.Animales)
				{
					Hacer(A, EHacer::Quieto, FMath::FRandRange(4.f, 9.f));
				}
			}
			else
			{
				const bool bCarrera = Md < 4200.0 || G.Cansancio > 0.f;
				G.Cansancio += bCarrera ? Dt : 0.f;
				for (FAnimal& A : G.Animales)
				{
					A.Hacer = EHacer::Acechar;
					A.Queda = 3.f;
					A.Destino = Mejor->Centro;
					A.VelQuerida = bCarrera ? E.VelCorrer * 0.85f : E.VelAndar * 1.2f;
				}
				FVector Media = FVector::ZeroVector;
				for (const FAnimal& A : G.Animales)
				{
					Media += A.Pos / G.Animales.Num();
				}
				G.Centro = Media;
				if (Md < 3200.0)
				{
					Mejor->Amenaza = G.Centro;
					Mejor->Miedo = FMath::Max(Mejor->Miedo, 5.f);
					for (FAnimal& P : Mejor->Animales)
					{
						if (P.Hacer != EHacer::Huir)
						{
							P.Hacer = EHacer::Huir;
							P.Queda = FMath::FRandRange(0.f, 0.5f);
						}
					}
				}
			}
		}
	}

	// Cambian de pasto: el grupo entero se va poco a poco a otro sitio (los que beben, a la orilla)
	if (G.Miedo <= 0.f && E.Tipo != ETipoAnimal::Rapaz && E.Tipo != ETipoAnimal::Reptil)
	{
		G.Mudanza -= Dt * FMath::Max(0.1f, Actividad(E));
		if (G.Mudanza <= 0.f)
		{
			G.Mudanza = E.Tipo == ETipoAnimal::Pez ? FMath::FRandRange(8.f, 25.f) : FMath::FRandRange(50.f, 130.f);
			FVector Mejor = G.Centro;
			float Puntos = -1.f;
			for (int32 i = 0; i < 5; ++i)
			{
				const FVector2D D = FVector2D(G.Centro) + FMath::RandPointInCircle(E.Tipo == ETipoAnimal::Pez ? 2500.f : 6000.f);
				FVector P, N;
				if (Habitable(E, D, P, N) && FVector2D::Distance(D, FVector2D(Jugador)) > E.Alerta)
				{
					const float V = Mapa->Muestra(D.X, D.Y).Agua * 0.6f + FMath::FRand();
					if (V > Puntos)
					{
						Puntos = V;
						Mejor = P;
					}
				}
			}
			G.Centro = Mejor;
		}
	}
}

void AFaunaSalvaje::MoverTierra(FGrupo& G, FAnimal& A, float Dt, double Dist)
{
	const FEspecieAnimal& E = Datos->Especies[A.Especie];
	A.Queda -= Dt;
	if (A.Hacer == EHacer::Huir)
	{
		if (A.Queda <= 0.f)
		{
			A.VelQuerida = E.VelCorrer * A.Ritmo;
			const FVector Fuera = (A.Pos - G.Amenaza).GetSafeNormal2D();
			const double Onda = 22.0 * FMath::Sin(GetWorld()->GetTimeSeconds() * 0.7 + A.Escala * 50.0);
			A.GiroQuerido = float(Fuera.Rotation().Yaw + Onda) + A.Desvio;
		}
	}
	else if (A.Hacer == EHacer::Andar || A.Hacer == EHacer::Acechar)
	{
		const FVector Va = A.Destino - A.Pos;
		A.GiroQuerido = float(Va.Rotation().Yaw) + A.Desvio;
		if (Va.Size2D() < FMath::Max(120.f, E.Cuerpo * 2.f) || A.Queda <= 0.f)
		{
			Elegir(G, A);
		}
	}
	else if (A.Queda <= 0.f)
	{
		Elegir(G, A);
	}

	// Al terminar de tumbarse, se queda tumbado
	if (A.Anim && (A.Hacer == EHacer::Tumbado || A.Hacer == EHacer::Dormido) && E.Tumbarse.Get() && A.Anim->GetActual() == E.Tumbarse.Get()
		&& A.Anim->Queda() < 0.35f)
	{
		A.Anim->Poner(A.Hacer == EHacer::Dormido && E.Dormido.Get() ? E.Dormido.Get() : E.Tumbado.Get(), A.Ritmo, true, 0.35f);
	}

	A.Vel = FMath::FInterpConstantTo(A.Vel, A.VelQuerida, Dt, A.VelQuerida > A.Vel ? E.VelCorrer * 0.7f : E.VelCorrer * 0.9f);
	const float GiroMax = A.Hacer == EHacer::Vigilar ? 110.f : FMath::GetMappedRangeValueClamped(FVector2f(0.f, E.VelCorrer), FVector2f(75.f, 130.f), A.Vel);
	const float Falta = FMath::FindDeltaAngleDegrees(A.Giro, A.GiroQuerido);
	const bool bParado = A.Vel < 5.f;
	if (!bParado || (A.Hacer == EHacer::Vigilar && FMath::Abs(Falta) > 25.f) || A.VelQuerida > 5.f)
	{
		A.Giro = FRotator::NormalizeAxis(A.Giro + FMath::Clamp(Falta, -GiroMax * Dt, GiroMax * Dt));
	}

	if (A.Vel > 1.f)
	{
		const FVector Dir = FRotator(0.f, A.Giro, 0.f).Vector();
		// Arboles, rocas, agua, pueblos y cuestas: se mira un poco por delante y se rodea
		A.MirarFrente -= Dt;
		if (A.MirarFrente <= 0.f && Dist < 22000.0)
		{
			A.MirarFrente = A.Vel > 300.f ? 0.16f : 0.4f;
			const double Delante = 160.0 + E.Cuerpo * 2.0 + A.Vel * 0.55;
			auto Libre = [&](float Angulo)
			{
				const FVector D = FRotator(0.f, A.Giro + Angulo, 0.f).Vector();
				const FVector Pecho = A.Pos + FVector(0.0, 0.0, FMath::Max(55.0, E.Cuerpo * 1.3));
				FHitResult H;
				FVector P, N;
				const FVector Sitio = A.Pos + D * Delante;
				if (GetWorld()->SweepSingleByObjectType(H, Pecho, Pecho + D * Delante + FVector(0.0, 0.0, 30.0), FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic),
					FCollisionShape::MakeSphere(E.Cuerpo * 0.55f), FCollisionQueryParams(SCENE_QUERY_STAT(Fauna), false)) && !Cast<ALandscapeProxy>(H.GetActor()))
				{
					return false;
				}
				const FMuestraNaturaleza M = Mapa->Muestra(Sitio.X, Sitio.Y);
				return M.Protegido < 0.3f && Mapa->Suelo(Sitio.X, Sitio.Y, P, N) && P.Z > UMapaNaturaleza::NivelAgua + (E.Tipo == ETipoAnimal::Reptil ? -60.0 : 25.0) && N.Z > 0.76;
			};
			if (Libre(0.f))
			{
				A.Desvio = FMath::FInterpTo(A.Desvio, 0.f, 0.3f, 2.f);
				A.Atascado = 0.f;
			}
			else
			{
				const float Lado = A.Desvio < 0.f ? -1.f : A.Desvio > 0.f ? 1.f : (FMath::RandBool() ? 1.f : -1.f);
				bool bSale = false;
				for (const float Ang : {35.f, -35.f, 75.f, -75.f, 120.f, -120.f})
				{
					if (Libre(Ang * Lado))
					{
						A.Desvio = FMath::Clamp(A.Desvio + Ang * Lado, -150.f, 150.f);
						A.Giro = FRotator::NormalizeAxis(A.Giro + Ang * Lado * 0.25f);
						bSale = true;
						break;
					}
				}
				A.Atascado += 0.4f;
				if (!bSale || A.Atascado > 4.f)
				{
					A.Vel *= 0.3f;
					A.Desvio = 180.f;
					if (A.Atascado > 6.f && A.Hacer != EHacer::Huir)
					{
						A.Desvio = A.Atascado = 0.f;
						Hacer(A, EHacer::Quieto, 3.f);
					}
				}
			}
		}
		A.Pos += Dir * double(A.Vel * Dt);
		// Se separan entre ellos
		for (const FAnimal& O : G.Animales)
		{
			const FVector S = A.Pos - O.Pos;
			const double Min = (E.Cuerpo + Datos->Especies[O.Especie].Cuerpo) * 1.5;
			if (&O != &A && S.SizeSquared2D() < Min * Min)
			{
				A.Pos += S.GetSafeNormal2D() * FMath::Min(60.0 * Dt, Min - S.Size2D());
			}
		}
		A.MirarSuelo -= Dt;
		if (A.MirarSuelo <= 0.f)
		{
			A.MirarSuelo = Dist < 6000.0 ? 0.05f : Dist < 15000.0 ? 0.12f : 0.3f;
			FVector P, N;
			if (Mapa->Suelo(A.Pos.X, A.Pos.Y, P, N))
			{
				A.SueloZ = P.Z;
				A.Normal = FMath::Lerp(A.Normal, N, 0.35).GetSafeNormal();
			}
		}
		A.Pos.Z = FMath::FInterpTo(A.Pos.Z, A.SueloZ, double(Dt), 14.0);
		A.Pisada += A.Vel * Dt;
		if (Dist < 3500.0 && A.Pisada > E.Cuerpo * 1.6f)
		{
			A.Pisada = 0.f;
			const EBioma B = EBioma(Mapa->Muestra(A.Pos.X, A.Pos.Y).A);
			if (B == EBioma::Pinar || B == EBioma::Taiga || B == EBioma::LlanuraNevada || B == EBioma::Cordillera || B == EBioma::Glaciar || B == EBioma::Desierto)
			{
				if (AAmbienteNatural* S = AAmbienteNatural::Obtener(GetWorld()))
				{
					S->Huella(A.Pos, A.Giro, FMath::Clamp(E.Cuerpo * 0.3f, 8.f, 40.f));
				}
			}
		}
	}
	// Animacion segun la velocidad de verdad
	if (A.Anim && A.Cuerpo)
	{
		const float V = A.Vel / FMath::Max(0.1f, A.Escala);
		const float Corte = (E.AnimAndar * 1.9f + E.AnimCorrer * 0.45f) * 0.5f;
		if (V > 8.f)
		{
			const bool bCorre = V > Corte && E.Correr.Get();
			A.Anim->Poner(bCorre ? E.Correr.Get() : E.Andar.Get(), FMath::Clamp(V / (bCorre ? E.AnimCorrer : E.AnimAndar), 0.5f, 2.2f), true, 0.25f);
		}
		else if (A.VelQuerida < 1.f && (A.Anim->GetActual() == E.Andar.Get() || A.Anim->GetActual() == E.Correr.Get()))
		{
			A.Anim->Poner(A.Hacer == EHacer::Comer && E.Comer.Num() ? Una(E.Comer) : Una(E.Quieto), A.Ritmo, true, 0.35f);
		}
	}
}

void AFaunaSalvaje::MoverAire(FGrupo& G, FAnimal& A, float Dt)
{
	const FEspecieAnimal& E = Datos->Especies[A.Especie];
	A.Queda -= Dt;
	const bool bRapaz = E.Tipo == ETipoAnimal::Rapaz;
	if (A.Hacer == EHacer::Volar && !bRapaz && A.Queda > 0.f && A.Queda < 1.f)
	{
		return;                           // aun no ha reaccionado
	}
	const double T = GetWorld()->GetTimeSeconds();
	FVector Meta;
	if (A.Hacer == EHacer::Posarse)
	{
		Meta = A.Destino;
		const double D = FVector::Dist2D(A.Pos, Meta);
		Meta.Z += FMath::Clamp(D * 0.35, 0.0, 1800.0);
		if (D < 130.0 && A.Pos.Z - A.Destino.Z < 130.0)
		{
			A.Pos = A.Destino;
			A.SueloZ = A.Destino.Z;
			A.Vel = 0.f;
			A.Vel3 = FVector::ZeroVector;
			A.Alabeo = 0.f;
			Hacer(A, EHacer::Quieto, FMath::FRandRange(1.f, 4.f));
			return;
		}
	}
	else
	{
		// Circulos alrededor del grupo, cada uno con su radio y su altura
		const double Fase = A.Escala * 400.0 + (bRapaz ? 0.0 : G.Semilla % 628 / 100.0);
		const double Radio = bRapaz ? 9000.0 : 2600.0 + 900.0 * FMath::Frac(A.Escala * 37.0);
		const double W = E.VelCorrer / Radio;
		Meta = FVector(G.Centro.X, G.Centro.Y, G.Centro.Z) + FVector(FMath::Cos(T * W + Fase), FMath::Sin(T * W + Fase), 0.0) * Radio;
		Meta.Z = FMath::Max(G.Centro.Z, A.SueloZ) + (bRapaz ? 6500.0 + 1200.0 * FMath::Sin(T * 0.05 + Fase) : AlturaVuelo + 500.0 * FMath::Sin(T * 0.4 + Fase));
	}
	A.MirarSuelo -= Dt;
	if (A.MirarSuelo <= 0.f)
	{
		A.MirarSuelo = 0.5f;
		FVector P, N;
		const FVector D = A.Pos + A.Vel3 * 0.8;
		if (Mapa->Suelo(D.X, D.Y, P, N))
		{
			A.SueloZ = P.Z;
		}
	}
	if (A.Hacer != EHacer::Posarse)
	{
		Meta.Z = FMath::Max(Meta.Z, A.SueloZ + 900.0);
	}
	const double Rapidez = E.VelCorrer * (A.Hacer == EHacer::Posarse ? FMath::GetMappedRangeValueClamped(FVector2D(200.0, 2500.0), FVector2D(0.35, 0.9), FVector::Dist(A.Pos, A.Destino)) : 1.0);
	const FVector Quiere = (Meta - A.Pos).GetSafeNormal() * Rapidez;
	const FVector Antes = A.Vel3;
	A.Vel3 = FMath::VInterpTo(A.Vel3, Quiere, Dt, A.Hacer == EHacer::Posarse ? 2.6f : 1.5f);
	A.Pos += A.Vel3 * Dt;
	if (A.Hacer != EHacer::Posarse)
	{
		A.Pos.Z = FMath::Max(A.Pos.Z, A.SueloZ + 10.0);
	}
	const float GiroNuevo = float(A.Vel3.Rotation().Yaw);
	const float Vuelta = FMath::FindDeltaAngleDegrees(A.Giro, GiroNuevo) / FMath::Max(Dt, 0.001f);
	A.Giro = GiroNuevo;
	A.Alabeo = FMath::FInterpTo(A.Alabeo, FMath::Clamp(Vuelta * 0.6f, -45.f, 45.f), Dt, 3.f);
	if (A.Anim)
	{
		// Sube batiendo las alas; si baja o va lanzado, planea
		const bool bPlanea = E.Planear.Get() && (bRapaz ? FMath::Sin(T * 0.21 + A.Escala * 90.0) > -0.8 : A.Vel3.Z < -60.0 && A.Hacer != EHacer::Posarse);
		A.Anim->Poner(bPlanea ? E.Planear.Get() : E.Volar.Get(), (bRapaz ? 0.75f : 1.15f) * A.Ritmo, true, 0.35f);
	}
}

void AFaunaSalvaje::MoverAgua(FGrupo& G, FAnimal& A, const FVector& Jugador, float Dt)
{
	const FEspecieAnimal& E = Datos->Especies[A.Especie];
	A.Queda -= Dt;
	const double D = FVector::Dist(A.Pos, Jugador);
	if (D < E.Huida && A.Hacer != EHacer::Huir)
	{
		A.Hacer = EHacer::Huir;
		A.Queda = FMath::FRandRange(1.2f, 2.5f);
		A.Destino = A.Pos + (A.Pos - Jugador).GetSafeNormal2D() * 1500.0 + FVector(FMath::RandPointInCircle(500.f), 0.0);
		A.VelQuerida = E.VelCorrer;
	}
	else if (A.Queda <= 0.f || FVector::Dist2D(A.Pos, A.Destino) < 120.0)
	{
		Elegir(G, A);
	}
	const FVector Va = A.Destino - A.Pos;
	A.Vel = FMath::FInterpTo(A.Vel, A.VelQuerida, Dt, A.VelQuerida > A.Vel ? 5.f : 1.2f);
	const float Falta = FMath::FindDeltaAngleDegrees(A.Giro, float(Va.Rotation().Yaw));
	const float Max = A.Hacer == EHacer::Huir ? 320.f : 90.f;
	const float Paso = FMath::Clamp(Falta * 2.5f, -Max, Max) * Dt;
	A.Giro = FRotator::NormalizeAxis(A.Giro + Paso);
	const FVector Nueva = A.Pos + FRotator(0.f, A.Giro, 0.f).Vector() * double(A.Vel * Dt);
	A.MirarSuelo -= Dt;
	if (A.MirarSuelo <= 0.f)
	{
		A.MirarSuelo = 0.25f;
		FVector P, N;
		const FVector Frente = A.Pos + FRotator(0.f, A.Giro, 0.f).Vector() * 250.0;
		if (Mapa->Suelo(Frente.X, Frente.Y, P, N))
		{
			A.SueloZ = P.Z;
			if (P.Z > UMapaNaturaleza::NivelAgua - 110.0)
			{
				A.Destino = G.Centro;     // poco fondo: vuelta
				A.Queda = 4.f;
				A.Giro = FRotator::NormalizeAxis(A.Giro + 60.f);
			}
		}
	}
	A.Pos = Nueva;
	const double Techo = UMapaNaturaleza::NivelAgua - 45.0;
	const double Z = FMath::Lerp(FMath::Min(A.SueloZ + 35.0, Techo), Techo, 0.35 + 0.5 * FMath::Frac(A.Escala * 53.0));
	A.Pos.Z = FMath::FInterpTo(A.Pos.Z, FMath::Max(Z, A.SueloZ + 20.0), double(Dt), 0.8);
	if (A.Anim)
	{
		A.Anim->Poner(E.Andar.Get(), FMath::Clamp(0.6f + A.Vel / FMath::Max(1.f, E.VelAndar) * 0.5f, 0.6f, 2.6f), true, 0.2f);
	}
}

void AFaunaSalvaje::Colocar(FAnimal& A, float Dt)
{
	const FEspecieAnimal& E = Datos->Especies[A.Especie];
	FRotator R(0.f, A.Giro, 0.f);
	if (EsAve(E) && A.Vel3.SizeSquared() > 1.0)
	{
		R.Pitch = FMath::Clamp(float(A.Vel3.Rotation().Pitch) * 0.7f, -35.f, 40.f);
		R.Roll = A.Alabeo;
	}
	else if (E.Tipo != ETipoAnimal::Pez)
	{
		// Sigue la cuesta con el cuerpo, no del todo de lado
		const FVector Local = R.UnrotateVector(A.Normal);
		R.Pitch = float(FMath::RadiansToDegrees(FMath::Atan2(-Local.X, Local.Z))) * 0.85f;
		R.Roll = float(FMath::RadiansToDegrees(FMath::Atan2(Local.Y, Local.Z))) * 0.3f;
	}
	const FQuat Q = R.Quaternion() * FRotator(0.f, E.GiroMalla, 0.f).Quaternion();
	A.Cuerpo->SetWorldTransform(FTransform(Q, A.Pos, FVector(A.Escala)), false, nullptr, ETeleportType::None);
	if (A.Choque)
	{
		A.Choque->SetWorldLocation(A.Pos + FVector(0.0, 0.0, A.Choque->GetScaledCapsuleHalfHeight()));
	}
}

void AFaunaSalvaje::Tick(float Dt)
{
	Super::Tick(Dt);
	const APlayerController* Pc = GetWorld()->GetFirstPlayerController();
	const APawn* Yo = Pc ? Pc->GetPawn() : nullptr;
	if (!Yo || !Pc->PlayerCameraManager)
	{
		return;
	}
	if (!Clima.IsValid())
	{
		Clima = AClimaMundo::Obtener(GetWorld());
	}
	const FVector Jugador = Yo->GetActorLocation();
	if (FVector::DistSquared2D(Jugador, UltimoJugador) > FMath::Square(20000.0))
	{
		DesdeSalto = 0.f;
	}
	UltimoJugador = Jugador;
	DesdeSalto += Dt;
	const float VelJugador = float(Yo->GetVelocity().Size());

	Revisar -= Dt;
	const bool bPiensa = Revisar <= 0.f;
	if (bPiensa)
	{
		Revisar = 0.25f;
		RevisarCuadros(Jugador);
	}
	const FVector Cam = Pc->PlayerCameraManager->GetCameraLocation();
	for (TPair<FIntPoint, TArray<FGrupo>>& C : Cuadros)
	{
		for (int32 i = 0; i < C.Value.Num(); ++i)
		{
			FGrupo& G = C.Value[i];
			if (!G.bActivo)
			{
				continue;
			}
			if (bPiensa)
			{
				Pensar(G, i, Jugador, VelJugador, 0.25f);
			}
			for (FAnimal& A : G.Animales)
			{
				const double Dist = FVector::Dist(A.Pos, Cam);
				A.Pendiente += Dt;
				A.bVisto = A.Cuerpo->WasRecentlyRendered(0.3f);
				const float Paso = Dist < 7000.0 && A.bVisto ? 0.f : Dist < 15000.0 ? (A.bVisto ? 0.03f : 0.1f) : (A.bVisto ? 0.05f : 0.25f);
				if (A.Pendiente < Paso)
				{
					continue;
				}
				const float T = FMath::Min(A.Pendiente, 0.3f);
				A.Pendiente = 0.f;
				const FEspecieAnimal& E = Datos->Especies[A.Especie];
				const bool bAire = E.Tipo == ETipoAnimal::Rapaz || (E.Tipo == ETipoAnimal::Ave && (A.Hacer == EHacer::Volar || A.Hacer == EHacer::Posarse));
				if (bAire)
				{
					MoverAire(G, A, T);
				}
				else if (E.Tipo == ETipoAnimal::Pez)
				{
					MoverAgua(G, A, Jugador, T);
				}
				else
				{
					MoverTierra(G, A, T, Dist);
				}
				// Los grandes chocan con el jugador (solo al lado)
				const bool bChoca = Dist < 2500.0 && !EsAve(E) && E.Tipo != ETipoAnimal::Pez && E.Cuerpo > 30.f;
				if (bChoca && !A.Choque)
				{
					if (ChoquesLibres.Num())
					{
						A.Choque = ChoquesLibres.Pop();
					}
					else
					{
						A.Choque = NewObject<UCapsuleComponent>(this);
						A.Choque->SetUsingAbsoluteLocation(true);
						A.Choque->SetUsingAbsoluteRotation(true);
						A.Choque->SetCollisionObjectType(ECC_WorldDynamic);
						A.Choque->SetCollisionResponseToAllChannels(ECR_Ignore);
						A.Choque->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
						A.Choque->SetCanEverAffectNavigation(false);
						A.Choque->CanCharacterStepUpOn = ECB_No;
						A.Choque->SetupAttachment(RootComponent);
						A.Choque->RegisterComponent();
						Choques.Add(A.Choque);
					}
					A.Choque->SetCapsuleSize(E.Cuerpo, FMath::Max(E.Cuerpo, 60.f));
					A.Choque->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
				}
				else if (!bChoca && A.Choque)
				{
					A.Choque->SetCollisionEnabled(ECollisionEnabled::NoCollision);
					ChoquesLibres.Add(A.Choque);
					A.Choque = nullptr;
				}
				Colocar(A, T);
			}
		}
	}
	if (bPiensa && Clima.IsValid() && GetWorld()->GetTimeSeconds() > Clima->UltimoTrueno)
	{
		TruenoOido = Clima->UltimoTrueno;
	}
	if (CVarVer.GetValueOnGameThread() > 0 && bPiensa && FMath::FRand() < 0.1f)
	{
		for (const TPair<FIntPoint, TArray<FGrupo>>& C : Cuadros)
		{
			for (const FGrupo& G : C.Value)
			{
				if (G.bActivo && G.Animales.Num())
				{
					const FAnimal& A = G.Animales[0];
					UE_LOG(LogTemp, Display, TEXT("Fauna: %s x%d a %.0f m, hace %d, vel %.0f, pos %s"), *Datos->Especies[G.Especie].Nombre.ToString(), G.Animales.Num(),
						FVector::Dist(A.Pos, Jugador) / 100.0, int32(A.Hacer), A.Vel, *A.Pos.ToCompactString());
				}
			}
		}
	}
}
