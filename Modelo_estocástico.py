import os
import warnings
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Silenciar advertencias de librerías
warnings.filterwarnings('ignore')

from analisis_seg_abc_xyz import lector_ventas, calcular_abc

# ==============================================================================
# 0. CONFIGURACIÓN DE RUTAS DINÁMICAS (Inmune a cambios de carpeta)
# ==============================================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ruta_consocompras = os.path.join(BASE_DIR, "historico_consolidado_compras.csv")

# Parámetros Financieros Globales
TASA_HOLDING_ANUAL = 0.20        # 20% anual de costo de mantener inventario
NIVEL_SERVICIO_TARGET = 0.95     # 95% de ciclo de servicio
LEAD_TIME_DIAS = 5               # Lead time estimado en días
SEMILLA = 42                     # Hace reproducibles los resultados de la simulación
MARGEN_COSTO_ESTIMADO = 0.70     # Si no hay costo unitario explícito, se estima 70% del precio



# ==============================================================================
# 1. CARGA Y PREPARACIÓN DE DATOS
# ==============================================================================



print("[*] Cargando datos historicos y segmentacion ABC...")
df_ventas = lector_ventas()
df_abc = calcular_abc(df_ventas)
np.random.seed(SEMILLA)

# Las líneas sin CODIGO no se pueden asignar a un SKU y quedan fuera del análisis
sin_codigo = df_ventas['CODIGO'].isna()
if sin_codigo.any():
    print(f"[!] {sin_codigo.sum():,} lineas sin CODIGO excluidas (S/ {df_ventas.loc[sin_codigo, 'TOTAL.1'].sum():,.2f})")

def lector_compras():
    if os.path.exists(ruta_consocompras):
        df = pd.read_csv(ruta_consocompras)
        df['FECHA'] = pd.to_datetime(df['FECHA'], dayfirst=True)
        return df
    return pd.DataFrame()

# Filtrar ventas de productos Clase A (Top de Facturación)
def demadiaria(df_abc, df_ventas):
    codigos_A = df_abc[df_abc["ABC"] == "A"]['CODIGO']
    return df_ventas[df_ventas['CODIGO'].isin(codigos_A)].copy()

# Estadísticas de Demanda Diaria por SKU
# El lead time está en días calendario, así que los días sin ventas cuentan como demanda 0
def estadisticas(df_ventas_A, fecha_inicio, fecha_fin):
    calendario = pd.date_range(fecha_inicio, fecha_fin, freq='D')
    demanda = df_ventas_A.pivot_table(
        index='CODIGO', columns='FECHA', values='CANTIDAD', aggfunc='sum', fill_value=0
    ).reindex(columns=calendario, fill_value=0)
    return pd.DataFrame({
        'mean': demanda.mean(axis=1),
        'std': demanda.std(axis=1),
        'count': (demanda > 0).sum(axis=1)   # días con ventas
    }).rename_axis('CODIGO').reset_index()

df_ventas_A = demadiaria(df_abc, df_ventas)
f_estadistica = estadisticas(df_ventas_A, df_ventas['FECHA'].min(), df_ventas['FECHA'].max())

# ==============================================================================
# 2. MOTOR MONTE CARLO & EVALUACIÓN FINANCIERA (Punto 2)
# ==============================================================================
def montecarlo_simulacion_financiera(media_d, std_d, lead_time=LEAD_TIME_DIAS, n_sims=10000):
    """
    Simula 10,000 escenarios de demanda en Lead Time y calcula ROP, SS y Faltantes esperados.
    """
    mu_lt = media_d * lead_time
    sigma_lt = std_d * np.sqrt(lead_time)
    
    if sigma_lt <= 0:
        demandas_sim = np.full(n_sims, mu_lt)
    else:
        demandas_sim = np.maximum(0, np.random.normal(loc=mu_lt, scale=sigma_lt, size=n_sims))
    
    rop = np.percentile(demandas_sim, NIVEL_SERVICIO_TARGET * 100)
    ss = max(0, rop - mu_lt)
    
    # Demanda promedio en riesgo que excedió la media durante el Lead Time
    unidades_en_riesgo = np.mean(np.maximum(0, demandas_sim - mu_lt))
    
    return pd.Series({
        'DEMANDA_ESPERADA_LT': round(mu_lt, 2),
        'ROP': int(np.ceil(rop)),
        'STOCK_SEGURIDAD': int(np.ceil(ss)),
        'UNIDADES_RIESGO_LT': round(unidades_en_riesgo, 2)
    })

print("[*] Ejecutando 10,000 iteraciones Monte Carlo por SKU...")
metricas_mc = f_estadistica.apply(
    lambda r: montecarlo_simulacion_financiera(r['mean'], r['std']), 
    axis=1
)
f_estadistica = pd.concat([f_estadistica, metricas_mc], axis=1)

# Extraer Nombre del Producto y Marca (el más frecuente por SKU para evitar duplicados)
info_catalogo = df_ventas_A.groupby('CODIGO').agg({
    'PRODUCTO': lambda x: x.mode()[0] if not x.empty and not x.mode().empty else 'SIN DESCRIPCION',
    'MARCA': lambda x: x.mode()[0] if ('MARCA' in df_ventas_A.columns and not x.empty and not x.mode().empty) else 'UNQ'
}).reset_index()

f_estadistica = f_estadistica.merge(info_catalogo, on='CODIGO', how='left')

# Cálculo vectorizado de precios promedio (TOTAL.1 = importe de la línea)
totales_por_sku = df_ventas_A.groupby('CODIGO', as_index=False).agg({
    'TOTAL.1': 'sum',
    'CANTIDAD': 'sum'
})
totales_por_sku['PRECIO_PROMEDIO'] = np.where(
    totales_por_sku['CANTIDAD'] > 0,
    totales_por_sku['TOTAL.1'] / totales_por_sku['CANTIDAD'],
    0.0
)
precio_promedio = totales_por_sku[['CODIGO', 'PRECIO_PROMEDIO']]

f_estadistica = f_estadistica.merge(precio_promedio, on='CODIGO', how='left')
f_estadistica = f_estadistica.merge(df_abc[['CODIGO', 'TOTAL', 'ABC']], on='CODIGO', how='left')

# Cálculos Financieros
f_estadistica['COSTO_ESTIMADO_UNIT'] = (f_estadistica['PRECIO_PROMEDIO'] * MARGEN_COSTO_ESTIMADO).round(2)
f_estadistica['INVERSION_CAPITAL_SS'] = (f_estadistica['STOCK_SEGURIDAD'] * f_estadistica['COSTO_ESTIMADO_UNIT']).round(2)
f_estadistica['HOLDING_COST_ANUAL'] = (f_estadistica['INVERSION_CAPITAL_SS'] * TASA_HOLDING_ANUAL).round(2)
f_estadistica['VALOR_VENTAS_PROTEGIDAS'] = (f_estadistica['STOCK_SEGURIDAD'] * f_estadistica['PRECIO_PROMEDIO']).round(2)

# ==============================================================================
# 3. EXPORTACIÓN DE RESULTADOS EN EXCEL Y CSV (Punto 3 con protección de bloqueo)
# ==============================================================================
# Ordenar por mayor impacto de capital
f_estadistica = f_estadistica.sort_values(by='INVERSION_CAPITAL_SS', ascending=False).reset_index(drop=True)

# Reordenar y renombrar columnas
columnas_ordenadas = [
    'CODIGO', 'PRODUCTO', 'MARCA', 'ABC',
    'TOTAL', 'PRECIO_PROMEDIO', 'COSTO_ESTIMADO_UNIT',
    'mean', 'std', 'count',
    'DEMANDA_ESPERADA_LT', 'ROP', 'STOCK_SEGURIDAD',
    'INVERSION_CAPITAL_SS', 'HOLDING_COST_ANUAL', 'VALOR_VENTAS_PROTEGIDAS'
]

# Filtrar solo columnas existentes
columnas_finales = [c for c in columnas_ordenadas if c in f_estadistica.columns]

reporte_final = f_estadistica[columnas_finales].rename(columns={
    'CODIGO': 'SKU',
    'PRODUCTO': 'NOMBRE_PRODUCTO',
    'MARCA': 'MARCA',
    'mean': 'DEMANDA_MEDIA_DIARIA',
    'std': 'DESV_ESTANDAR_DIARIA',
    'count': 'DIAS_CON_VENTAS',
    'TOTAL': 'VENTAS_TOTALES_HISTORICAS'
})

# Exportar a CSV con protección contra bloqueo de archivo
ruta_csv_salida = os.path.join(BASE_DIR, "reporte_politica_inventarios_rop_ss.csv")
try:
    reporte_final.to_csv(ruta_csv_salida, index=False, encoding='utf-8-sig')
    print(f" -> CSV generado:   {ruta_csv_salida}")
except PermissionError:
    ruta_csv_salida = os.path.join(BASE_DIR, "reporte_politica_inventarios_rop_ss_nuevo.csv")
    reporte_final.to_csv(ruta_csv_salida, index=False, encoding='utf-8-sig')
    print(f" [!] CSV principal abierto en Excel. Guardado como: {ruta_csv_salida}")

# Exportar a Excel con formato multi-hoja y protección contra bloqueo
ruta_excel_salida = os.path.join(BASE_DIR, "reporte_politica_inventarios_rop_ss.xlsx")
resumen_ejecutivo = pd.DataFrame({
    'Metrica': [
        'Total SKUs Analizados (Clase A)',
        'Nivel de Servicio Objetivo (Service Level)',
        'Lead Time Promedio Considerado (Dias)',
        'Capital Total Inmovilizado en Stock de Seguridad',
        'Costo Anual de Almacenaje / Posesion (Holding Cost 20%)',
        'Valor Total de Ventas Blindadas contra Quiebres'
    ],
    'Valor': [
        len(reporte_final),
        f"{int(NIVEL_SERVICIO_TARGET * 100)}%",
        f"{LEAD_TIME_DIAS} dias",
        f"S/ {reporte_final['INVERSION_CAPITAL_SS'].sum():,.2f}",
        f"S/ {reporte_final['HOLDING_COST_ANUAL'].sum():,.2f}",
        f"S/ {reporte_final['VALOR_VENTAS_PROTEGIDAS'].sum():,.2f}"
    ]
})

try:
    try:
        with pd.ExcelWriter(ruta_excel_salida, engine='openpyxl') as writer:
            resumen_ejecutivo.to_excel(writer, sheet_name='Resumen_Ejecutivo', index=False)
            reporte_final.to_excel(writer, sheet_name='Politica_Inventario_SKU', index=False)
        print(f"[OK] Excel generado: {ruta_excel_salida}")
    except PermissionError:
        ruta_excel_salida = os.path.join(BASE_DIR, "reporte_politica_inventarios_rop_ss_nuevo.xlsx")
        with pd.ExcelWriter(ruta_excel_salida, engine='openpyxl') as writer:
            resumen_ejecutivo.to_excel(writer, sheet_name='Resumen_Ejecutivo', index=False)
            reporte_final.to_excel(writer, sheet_name='Politica_Inventario_SKU', index=False)
        print(f" [!] Excel principal abierto en Excel. Guardado como: {ruta_excel_salida}")
except Exception as e:
    print(f"[!] No se pudo generar Excel: {e}")

print("\n" + "="*70)
print("[OK] REPORTE FINANCIERO Y OPERATIVO GENERADO CON EXITO")
print("="*70)
print("\n--- RESUMEN EJECUTIVO DEL IMPACTO ECONOMICO ---")
for _, r in resumen_ejecutivo.iterrows():
    print(f" * {r['Metrica']}: {r['Valor']}")
print("="*70 + "\n")

# Mostrar los 15 principales productos por inversión de seguridad
print("--- TOP 15 PRODUCTOS PRINCIPALES (MAYOR IMPACTO DE CAPITAL) ---")
top15 = reporte_final[['SKU', 'NOMBRE_PRODUCTO', 'MARCA', 'ROP', 'STOCK_SEGURIDAD', 'INVERSION_CAPITAL_SS']].head(15)
for idx, r in top15.iterrows():
    print(f"{idx+1:2d}. [{r['SKU']}] {r['NOMBRE_PRODUCTO']} ({r['MARCA']}) | ROP: {r['ROP']} | SS: {r['STOCK_SEGURIDAD']} | Cap. SS: S/ {r['INVERSION_CAPITAL_SS']:,.2f}")
print("="*70 + "\n")

# ==============================================================================
# 4. GRAFICACIÓN DEL PRODUCTO LÍDER
# ==============================================================================


def graficar_simulacion_sku(sku, nombre, media, std, rop, mu_lt):
    sigma = max(1e-4, std * np.sqrt(LEAD_TIME_DIAS))
    demandas_sim = np.maximum(0, np.random.normal(loc=mu_lt, scale=sigma, size=10000))
    
    plt.figure(figsize=(10, 5.5))
    plt.hist(demandas_sim, bins=50, color='skyblue', alpha=0.75, edgecolor='black', label='Escenarios Monte Carlo (N=10,000)')
    plt.axvline(rop, color='crimson', linestyle='--', linewidth=2.5, label=f'ROP (95% SL): {rop} unid.')
    plt.axvline(mu_lt, color='darkblue', linestyle='-', linewidth=2.5, label=f'Demanda Esperada (mu_LT): {mu_lt:.1f} unid.')
    
    nombre_corto = (nombre[:40] + '...') if len(str(nombre)) > 40 else str(nombre)
    plt.title(f'Simulacion Monte Carlo | SKU: {sku} - {nombre_corto}', fontsize=11, fontweight='bold')
    plt.xlabel('Unidades Demandadas durante Lead Time (5 dias)', fontsize=10)
    plt.ylabel('Frecuencia de Escenarios', fontsize=10)
    plt.legend(loc='upper right')
    plt.grid(True, linestyle=':', alpha=0.6)
    
    ruta_grafico = os.path.join(BASE_DIR, "grafico_montecarlo.png")
    plt.savefig(ruta_grafico, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"[OK] Grafico guardado en: {ruta_grafico}")

# Tomar el producto con mayor inversión de seguridad para el gráfico
if not reporte_final.empty:
    top_sku = reporte_final.iloc[0]
    graficar_simulacion_sku(
        top_sku['SKU'], 
        top_sku['NOMBRE_PRODUCTO'],
        top_sku['DEMANDA_MEDIA_DIARIA'], 
        top_sku['DESV_ESTANDAR_DIARIA'], 
        top_sku['ROP'], 
        top_sku['DEMANDA_ESPERADA_LT']
    )














