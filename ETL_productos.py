import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy import create_engine, text
import rutes_parametro

'''
Esto es para tener un control de la base de datos, era necesario un filtrado de codigos,
tanto depuracuion como vañidacion de algunos que no tiene nada que ver y se crearon de manera
rapida y descuidada, se limpia y se exporta para uso en sql, tambien se usa en este proyecto 
de otras maneras
'''

catalogo = rutes_parametro.catalogo
def lector_catalogo ():
    uso = pd.read_excel(catalogo)
    #Base primaria y Limpieza de Nulos
    uso['MARCA'] = uso['MARCA'].fillna('UNQ')
    uso['CODIGO'] = uso['CODIGO'].str.upper().str.strip().str.slice(0, 40)
    # Si falta Código, usamos el Index pegado a su Marca 
    codigos_huerfanos = uso.index.astype(str) + '-' + uso['MARCA'].astype(str)
    uso['CODIGO'] = uso['CODIGO'].fillna(codigos_huerfanos)
    
    #Solo si el CODIGO se repite, se le pega la MARCA
    repetidos_fase1 = uso.duplicated(subset=['CODIGO'], keep=False)
    uso.loc[repetidos_fase1, 'CODIGO'] = uso.loc[repetidos_fase1, 'CODIGO'].astype(str) + '-' + uso.loc[repetidos_fase1, 'MARCA'].astype(str)
    
    # 3. Y si AÚN así se siguen repitiendo (ej. 2 faros misma marca y código), les ponemos V1, V2
    repetidos_fase2 = uso.duplicated(subset=['CODIGO'], keep=False)
    contador = uso.groupby('CODIGO').cumcount()
    uso.loc[repetidos_fase2, 'CODIGO'] = uso.loc[repetidos_fase2, 'CODIGO'] + '-V' + (contador[repetidos_fase2] + 1).astype(str)
    uso.drop(columns = ['STOCK GEN'], inplace = True)
    uso.rename(columns = 
        {
        'CODIGO':'SKU_maestro',
        'NOMBRE':'nombre_producto',
        'MARCA':'marca',
        'PRECIO':'precio_base'
        }, inplace = True
        )
    return uso

df_limpio = lector_catalogo()

conexion_string = "mssql+pyodbc://LAPTOP-TLC/RpPharis_Analytics?driver=ODBC+Driver+17+for+SQL+Server&Trusted_Connection=yes"
motor_sql = create_engine(conexion_string)

print("Iniciando migración a SQL ...")
with motor_sql.begin() as conn:
    print("Limpiando la base de datos antigua...")
    conn.execute(text("DELETE FROM Dim_productos;"))
    conn.execute(text("DBCC CHECKIDENT ('Dim_productos', RESEED, 0);"))
    print("¡Base de datos limpia y lista!")
df_limpio.to_sql('Dim_productos', con=motor_sql, if_exists='append', index=False)
print("Se subio correctamente")

