import pandas as pd
import numpy as np
import rutes_parametro

ruta_consoventas = rutes_parametro.ruta_cv
def lector_ventas ():
    df = pd.read_csv(ruta_consoventas)
    df['FECHA'] = pd.to_datetime(df['FECHA'],dayfirst=True)
    #Las proformas son cotizaciones, no ventas
    df = df[(df['ESTADO']== 'GENERADA') & (df['DOCUMENTO'] != 'PROFORMA')].copy()
    return df
df = lector_ventas()

def calcular_abc(df):
    #TOTAL es el importe de todo el documento y se repite en cada linea,
    #el importe propio de cada producto es TOTAL.1
    df_abc = df.groupby('CODIGO', as_index=False).agg(
        TOTAL=('TOTAL.1', 'sum'),
        CANTIDAD=('CANTIDAD', 'sum')
    )
    df_abc = df_abc.sort_values(by='TOTAL', ascending=False).reset_index(drop=True)
    df_abc['ACUMULADO'] = (df_abc['TOTAL']/df_abc['TOTAL'].sum()).cumsum()*100
    condiciones = [
        df_abc['ACUMULADO'] <=80,
        df_abc['ACUMULADO'] <=95
    ]
    opciones = ['A', 'B']
    df_abc['ABC'] =  np.select(condiciones, opciones, default = 'C')
    return df_abc
df_abc= calcular_abc(df)

def calcular_xyz(df):
    df['MES'] = df['FECHA'].dt.strftime('%Y-%m')
    #creacuoion de la tabla ppivot con ceros y unos
    table = pd.pivot_table(df, values = 'CANTIDAD', index = ["CODIGO"], columns = ['MES'], aggfunc="sum",fill_value=0) 
    #El de los datos estaditicos son variables locales de uso global en la función
    media = table.mean(axis=1)
    desv=table.std(axis=1)
    cv = desv/media
    #SE preparó los datos para el uso de medidas estadisticas en el uso de una tabla por medio del DF    
    df_xyz = pd.DataFrame(
        {'CODIGO': table.index,
        'MEDIA_MENSUAL': media.values,
        'DESV_MENSUAL': desv.values,
        'CV': cv.values
        })
    #Asignaremso los valores en la tabla por el estblecimiento de las columnas y ejes en si
    #usamos fillna para no tener errores de falta de datos y que se reeemplcae con 0
    df_xyz['CV']= df_xyz['CV'].fillna(0)
    condiciones_xyz = [
        df_xyz['CV'] <= 0.5,
        df_xyz['CV'] <= 1.0        
    ]
    opciones_xyz = ['X','Y']
    df_xyz['XYZ'] = np.select(condiciones_xyz, opciones_xyz, default = 'Z') 
    return df_xyz
df_xyz = calcular_xyz(df)

def matriz_fina(df_abc, df_xyz):
    df_last = pd.merge(df_abc, df_xyz, on= 'CODIGO', how='inner')
    df_last['SEGMENTO'] = df_last['ABC'] + df_last['XYZ']
    
    matriz_resumen = pd.crosstab(df_last['ABC'], df_last['XYZ'], margins=True)
    print("\n=== MATRIZ DE SEGMENTACIÓN ABC / XYZ ===")
    print(matriz_resumen)


if __name__ == '__main__':
    df = lector_ventas()
    print(calcular_abc(df))
