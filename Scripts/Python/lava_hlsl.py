"""Codigo HLSL del lago de lava, las burbujas y el fuego de los pies (lo usa lava_liquida.py en nodos Custom).

Lago: P = metros desde el centro del lago; E.x = 0 centro .. 1 orilla; T = segundos; Depth = distancia en cm.
"""

HLSL_LAGO = r"""
struct Lago
{
    float h1(float2 p) { float3 q = frac(float3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
    float ruido(float2 p)
    {
        float2 i = floor(p); float2 f = frac(p); float2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
        return lerp(lerp(h1(i), h1(i + float2(1, 0)), u.x), lerp(h1(i + float2(0, 1)), h1(i + float2(1, 1)), u.x), u.y);
    }
    float fbm(float2 p, int n)
    {
        float s = 0.0; float a = 0.5;
        for (int i = 0; i < n; i++) { s += a * ruido(p); p = float2(p.x * 1.6 - p.y * 1.2, p.x * 1.2 + p.y * 1.6) + 7.1; a *= 0.5; }
        return s;
    }
    // Remolinos: el ruido se deforma con otro ruido que se mueve (los pliegues de un liquido espeso)
    float2 fundido(float2 p, float T, int n)
    {
        float2 q = p / 9.0;
        float2 a = float2(fbm(q + float2(0.0, T * 0.035), n), fbm(q + float2(5.2, 1.3 - T * 0.03), n));
        float2 b = float2(fbm(q + 3.2 * a + float2(1.7 + T * 0.05, 9.2), n), fbm(q + 3.2 * a + float2(8.3, 2.8 - T * 0.045), n));
        return float2(fbm(q + 2.6 * b, n), length(b - 0.47));
    }
    // Burbujas: una por celda y turno. x = altura de la cupula (m), y = calor que anade, z = piel de la cupula
    float3 burbujas(float2 p, float T, float celda)
    {
        float3 r = 0.0;
        float2 n = floor(p / celda);
        for (int j = -1; j <= 1; j++)
        for (int i = -1; i <= 1; i++)
        {
            float2 c = n + float2(i, j);
            float dur = 2.6 + 3.4 * h1(c + 3.7);
            float tt = T / dur + h1(c + 11.1) * 17.0;
            float turno = floor(tt); float f = tt - turno;
            float2 s = c + fmod(turno, 97.0) * 13.7;
            float hay = step(h1(s + 1.9), 0.55);
            float2 centro = (c + 0.25 + 0.5 * float2(h1(s + 5.3), h1(s + 8.9))) * celda;
            float R = celda * (0.10 + 0.15 * h1(s + 2.2));
            float d = length(p - centro);
            float3 b = 0.0;
            if (f < 0.6)
            {
                float k = smoothstep(0.0, 0.6, f); float rr = R * k; float x = saturate(1.0 - (d * d) / (rr * rr + 0.0001));
                b.x = sqrt(x) * rr * 0.75;
                b.y = (1.0 - smoothstep(0.0, R * 0.28, abs(d - rr))) * 0.5 * k;
                b.z = x;
            }
            else
            {
                float k = (f - 0.6) / 0.4; float rr = R * (1.0 + 1.7 * k); float fin = (1.0 - k) * (1.0 - k);
                float anillo = 1.0 - smoothstep(0.0, R * 0.45, abs(d - rr));
                b.x = anillo * R * 0.22 * fin;
                b.y = (anillo * 0.55 + (1.0 - smoothstep(0.0, rr, d)) * 0.9) * fin;
            }
            r = max(r, b * hay);
        }
        return r;
    }
    // Oleaje lento: x = altura (m), yz = pendiente
    float3 olas(float2 p, float T)
    {
        float3 r = 0.0; float2 d = float2(0.8, 0.6); float k = 0.13; float a = 0.085;
        for (int i = 0; i < 4; i++)
        {
            float f = dot(p, d) * k + T * (0.35 + 0.12 * i);
            r += float3(sin(f) * a, d * cos(f) * a * k);
            d = float2(d.x * -0.31 - d.y * 0.95, d.x * 0.95 - d.y * 0.31); k *= 1.45; a *= 0.72;
        }
        return r;
    }
    float altura(float2 p, float T)
    {
        return fundido(p, T, 4).x * 0.55 + burbujas(p, T, 5.5).x + burbujas(p + 31.7, T, 2.3).x;
    }
};
Lago L;
"""

# x = temperatura, y = piel, z = altura de las burbujas
LAGO = HLSL_LAGO + r"""
float lejos = saturate(Depth / 60000.0);
float2 m = L.fundido(P, T, 4);
float3 b = max(L.burbujas(P, T, 5.5), L.burbujas(P + 31.7, T, 2.3)) * saturate(2.0 - Depth / 15000.0);
// Lo que acaba de subir del fondo sale al rojo vivo; lo que lleva rato arriba se oscurece
float t = 0.40 + 1.25 * (m.x - 0.42) + 0.75 * m.y;
float piel = smoothstep(0.50, 0.62, L.fbm(P / 17.0 + m.x * 1.4 + float2(T * 0.012, 0.0), 3));
t -= piel * 0.24;
t -= smoothstep(0.80, 0.97, E.x) * (0.10 + 0.25 * m.x);
t += b.y - b.z * 0.09;
t = lerp(t, 0.56, lejos * 0.6);
return float3(saturate(t), piel, b.x);
"""

LAGO_NORMAL = HLSL_LAGO + r"""
float2 g = L.olas(P, T).yz;
float cerca = saturate(1.0 - Depth / 20000.0);
float d = 0.06 + Depth * 0.000012;
float h0 = L.altura(P, T);
g += float2(L.altura(P + float2(d, 0), T) - h0, L.altura(P + float2(0, d), T) - h0) / d * cerca;
g = clamp(g, -1.6, 1.6);
return normalize(float3(-g, 1.0));
"""

LAGO_OLAS = HLSL_LAGO + r"""
return float3(0.0, 0.0, L.olas(P, T).x * 100.0 * (1.0 - smoothstep(0.75, 0.93, E.x)));
"""

# Fuego de los pies: una llama por tarjeta que mira a la camara.
# D = edad (0..1), semilla, tipo (0 llama, 1 chispa). Sale rgb = luz, a = lo que tapa
FUEGO = HLSL_LAGO + r"""
float2 u = float2(UV.x * 2.0 - 1.0, 1.0 - UV.y);
float edad = saturate(D.x); float sem = D.y * 57.0;
float c = saturate(1.0 - length(float2(u.x, u.y * 2.0 - 1.0)));
float4 chispa = float4(float3(1.0, 0.42, 0.08) * 14.0 * c * c * (1.0 - edad), 0.0);
float2 q = float2(u.x * 1.5, u.y * 1.3 - T * 1.5) + sem;
float n = L.fbm(q * 1.6 + 100.0, 4); float n2 = L.fbm(q * 3.3 + 109.0, 3);
float x = u.x + (n - 0.47) * 1.3 * u.y;
float ancho = lerp(0.62, 0.04, pow(saturate(u.y), 0.75)) * smoothstep(0.0, 0.10, u.y);
float forma = saturate(1.0 - abs(x) / max(ancho, 0.02));
float vida = smoothstep(0.0, 0.18, edad) * (1.0 - smoothstep(0.55, 1.0, edad));
float f = saturate(forma * 1.6 - (1.0 - vida) * 1.1 - n2 * (0.45 + 0.9 * u.y) + 0.12) * vida;
f *= smoothstep(1.0, 0.85, abs(u.x));
float3 col = lerp(float3(0.9, 0.07, 0.005), float3(1.0, 0.36, 0.03), saturate(f * 2.2));
col = lerp(col, float3(1.0, 0.80, 0.34), saturate(f * 2.2 - 1.0) * (1.0 - u.y * 0.7));
float a = smoothstep(0.0, 0.5, f);
return D.z > 0.5 ? chispa : float4(col * a * 1.5, a * 0.5);
"""

# Burbujas y gotas de verdad (esferas): D = calor, semilla. Sale la temperatura
BURBUJA = HLSL_LAGO + r"""
float n = L.fbm(UV * float2(9.0, 5.0) + D.y * 31.0 + T * 0.08, 4);
float borde = 1.0 - saturate(dot(normalize(N), normalize(C)));
return saturate(D.x + (n - 0.47) * 0.9 - 0.22 + borde * 0.35);
"""
