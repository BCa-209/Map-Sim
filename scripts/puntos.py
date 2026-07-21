import pandas as pd

# ==========================
# Cargar el archivo generado
# ==========================
df = pd.read_csv("cuadrantes_169.csv")

# ==========================
# Buscar los límites exteriores
# ==========================
lat_min = min(
    df["SO_lat"].min(),
    df["SE_lat"].min(),
    df["NE_lat"].min(),
    df["NO_lat"].min()
)

lat_max = max(
    df["SO_lat"].max(),
    df["SE_lat"].max(),
    df["NE_lat"].max(),
    df["NO_lat"].max()
)

lon_min = min(
    df["SO_lon"].min(),
    df["SE_lon"].min(),
    df["NE_lon"].min(),
    df["NO_lon"].min()
)

lon_max = max(
    df["SO_lon"].max(),
    df["SE_lon"].max(),
    df["NE_lon"].max(),
    df["NO_lon"].max()
)

# ==========================
# Esquinas del cuadrante total
# ==========================
SO = (lat_min, lon_min)
SE = (lat_min, lon_max)
NE = (lat_max, lon_max)
NO = (lat_max, lon_min)

print("\nEsquinas del cuadrante total:\n")

print(f"SO (Suroeste): {SO}")
print(f"SE (Sureste) : {SE}")
print(f"NE (Noreste) : {NE}")
print(f"NO (Noroeste): {NO}")

# ==========================
# Guardar resultado
# ==========================
resultado = pd.DataFrame({
    "esquina": ["SO", "SE", "NE", "NO"],
    "latitud": [SO[0], SE[0], NE[0], NO[0]],
    "longitud": [SO[1], SE[1], NE[1], NO[1]]
})

resultado.to_csv("borde_total.csv", index=False)

print("\nArchivo guardado como borde_total.csv")