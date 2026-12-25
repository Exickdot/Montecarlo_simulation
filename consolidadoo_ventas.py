import pandas as pd
import os
import rutes_parametro

ruta_carpeta_ventas = rutes_parametro.ruta_v
lista_dataframes = []
def lector_ventas ():
    for arch in os.listdir(ruta_carpeta_ventas):
        if arch.endswith("xls"):
            #el uso de la terminacion cambia
            df_temporal = pd.read_excel(os.path.join(ruta_carpeta_ventas, arch), engine_kwargs={'ignore_workbook_corruption': True}
)
#El sistema exporta los registros pero no exactamente como archivos de excel, sino que los obliga a ser de ese tipo
#en este caso son archivos antiguos, pandas lo mira y no los lee, con  la ultima parte de la funcion
#omitimo la parte de innspeccion y hacemos que los lea de cualquier manera
            lista_dataframes.append(df_temporal)
    return lista_dataframes

uso_lector = lector_ventas()
df_consolidado = pd.concat(uso_lector, ignore_index = True)

#Establecemos el tipo de cambio
tipo_cambio = 3.80 

# Para ventas la columna se llama MONEDA (en mayúsculas) y puede haber varias columnas numéricas
es_dolar = df_consolidado['MONEDA'].str.strip() == 'US$'
columnas_a_convertir = ['PRECIO', 'TOTAL', 'TOTAL.1', 'SUBTOTAL']
for col in columnas_a_convertir:
    if col in df_consolidado.columns:
        df_consolidado.loc[es_dolar, col] = df_consolidado.loc[es_dolar, col] * tipo_cambio

df_consolidado.loc[es_dolar, 'MONEDA'] = 'S/.'

df_consolidado.to_csv("historico_consolidado_ventas.csv", index = False)

