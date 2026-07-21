import json
import random

# Configuración
ANCHO = 13
ALTO = 13
NUM_PASOS = 150         # 150 bloques temporales
PROB_ALERTA = 0.10      # 10% de probabilidad de alerta

predicciones = []

for paso in range(NUM_PASOS):
    datos = []

    for y in range(ALTO):
        for x in range(ANCHO):

            # Temperatura base típica de Puno
            temp = round(random.uniform(-8, 15), 1)

            # Variación temporal
            temp += round(paso * random.uniform(-0.2, 0.2), 1)

            datos.append({
                "x": x,
                "y": y,
                "temp": round(temp, 1),
                "bool": random.random() < PROB_ALERTA
            })

    predicciones.append({
        "paso": paso,
        "datos": datos
    })

json_final = {
    "predicciones": predicciones
}

with open("predicciones.json", "w", encoding="utf-8") as f:
    json.dump(json_final, f, indent=2, ensure_ascii=False)

print("Archivo generado correctamente.")