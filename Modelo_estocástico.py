#Uso del frente A, Análsis de compras y modelado del lead time
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import rutes_parametro
from analisis_seg_abc_xyz import lector_ventas,calcular_abc

ruta_consocompras = rutes_parametro.ruta_cc
df = lector_ventas()
df_abc= calcular_abc(df)

def lector_compras ():
    df = pd.read_csv(ruta_consocompras)
    df['FECHA'] = pd.to_datetime(df['FECHA'],dayfirst=True)
    return df

df1 = lector_compras()
provedores_10 = df1['PROVEEDOR'].value_counts().head(10)

'''
Necesito ordenar los datos para hallar el ciclo promedio de pedido que se tiene 
con cada proveedor de esta manera sera mas sencillo tener un conjunto de datos a
manera de serie que se puede analizar con scripts de lines de tiempo y ver los patrones de 
comportamiento en los cuales tenga una disposicion secuencial que se analice
'''

def analize_ciclo(df1):
    #ORDENAR POR PROVEEDOR Y POR FECHA
    df_ciclo = df1.sort_values(by = ['PROVEEDOR', 'FECHA']).reset_index(drop=True)
    df_ciclo['INTERVALO_COMPRA'] = df_ciclo.groupby('PROVEEDOR')['FECHA'].diff().dt.days
    df_ciclo = df_ciclo.drop_duplicates(subset=['PROVEEDOR', 'FECHA'])
    df_ciclo = df_ciclo[df_ciclo['INTERVALO_COMPRA'] > 0 ]
    df_ciclo = df_ciclo.groupby('PROVEEDOR')['INTERVALO_COMPRA'].agg(['mean','std',])
    return df_ciclo


def demadiaria (df_abc,df_ventas):
    #Esta variable es el filtro de los codigos o productos con A
    df_A = df_abc[df_abc["ABC"] == "A"]['CODIGO']

    #Esta otra no es el filtrado ni edentificado, en  base a la anterior saca de lla tabla maestra todos los A con toda su info
    df_ventas_A = df_ventas[df_ventas['CODIGO'].isin(df_A)]
    return df_ventas_A

#Para encontrar la demanda diaria
def estadisticas (df_ventas_A):
    df_ordenado = df_ventas_A.sort_values(by = ['FECHA', 'CODIGO']).reset_index(drop=True)
    ventas_diarias = df_ventas_A.groupby(['CODIGO', 'FECHA'], as_index=False)['CANTIDAD'].sum()
    para_dem = ventas_diarias.groupby('CODIGO')['CANTIDAD'].agg(['mean','std','count']).reset_index()
    #En el caso sallga un Nan y se pare o entorpesca el uso de los datos en las medidas estadisticas
    para_dem['std'] = para_dem['std'].fillna(0)

    return para_dem
f_estadistica = estadisticas(demadiaria (df_abc,df))
'''
Ahora se pone interessante, tengo que hacer la simulacion para los productos de tal manera que se pueda tener un stock minimo 
para cada uno de los productos con mayor demanda que se tenia o que se encontro en el analisis de A
'''
#TENER EN CUENTA QUE PARA ESTA PRIMERA ETAPA USAMOS EL LEAD TIME DE 5, ES UN DATO RESTRICTO, NO ES LA REALIDAD NI TIENE BASE
def montecarlo_start (media_demanda,desv_demanda, lead_time = 5):
    mu_lt = media_demanda * lead_time
    sigma_lt = desv_demanda * np.sqrt(lead_time)
    
    demandas_simuladas = np.random.normal(loc=mu_lt, scale=sigma_lt, size=10000)
    #loc es el promedio, scale la desviacion y size el numero o parametro de buble para los escenarios
    demandas_simuladas = np.maximum(0,demandas_simuladas)
    rop = np.percentile(demandas_simuladas,95)
    #Stock de seguridad
    sk_seguridad = rop - mu_lt
    return rop, sk_seguridad

producto_activo = f_estadistica[f_estadistica['count'] > 10].iloc[0]
codigo = producto_activo ['CODIGO']
media = producto_activo['mean']
dsv = producto_activo['std']

rop , sk_seguridad = montecarlo_start(media,dsv,lead_time=5)

'''
Para poder aplicar a todos los resultados o la columna que se tiene en si se puede usar
apply para establecer una funcion que se repita, esta funcion puede ser una lambda para
el uso mas simple
'''

f_estadistica[['ROP', 'SS']] = f_estadistica.apply(
    lambda fila: montecarlo_start(fila['mean'], fila['std'], lead_time=5), 
    axis=1, 
    result_type='expand'
)
f_estadistica['ROP'] = np.ceil(f_estadistica['ROP'])
f_estadistica['SS'] = np.ceil(f_estadistica['SS'])


#Primer intento de ver la parte económica o impacto del proyecto
f_estadistica = pd.merge(f_estadistica, df_abc[['CODIGO', 'TOTAL']], on='CODIGO', how='left')


def graficar_simulacion_sku(codigo, demandas_simuladas, rop, mu_lt):
    plt.hist(demandas_simuladas, bins=50, color='skyblue', alpha=0.7, edgecolor='black')
    
    plt.axvline(rop, color='red', linestyle='--', linewidth=2, label=f'ROP (95%): {rop:.0f}')
    plt.axvline(mu_lt, color='blue', linestyle='-', linewidth=2, label=f'Demanda Esperada: {mu_lt:.1f}')
    
    plt.savefig('grafico_montecarlo.png', dpi=300, bbox_inches='tight')
    plt.close()

'''
FALTA ESTUDIAR ESTA PARTE PARA EL USO DE LAS GRAFICAS Y SU USO YA SEA DENTRO O
FUERA DEL SISTEMA DE PY
'''
#Tomamos un producto de alta demanda para graficarlo:
producto_demo = f_estadistica[f_estadistica['count'] > 10].iloc[0]
sku_demo = producto_demo['CODIGO']
media_demo = producto_demo['mean']
desv_demo = producto_demo['std']

#Obtenemos sus 10,000 escenarios:
mu_lt_demo = media_demo * 5
sigma_lt_demo = desv_demo * np.sqrt(5)
demandas_demo = np.maximum(0, np.random.normal(mu_lt_demo, sigma_lt_demo, 10000))
rop_demo = np.percentile(demandas_demo, 95)

#Llamamos a la función para crear la imagen física:
graficar_simulacion_sku(sku_demo, demandas_demo, rop_demo, mu_lt_demo)


