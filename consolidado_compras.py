import pandas as pd
import os
import csv 
import rutes_parametro

ruta_carpeta_compras = rutes_parametro.ruta_c
lista_dataframes = []
def lector_compras ():
    for arch in os.listdir(ruta_carpeta_compras):
        if arch.endswith("xlsx"):
            #formato del archivo para que lea los que el sistema pueda exportar, se puede ampliar dependieno del 
            #formato dell cual se vayan a expoetar del sistema
            df_temporal = pd.read_excel(os.path.join(ruta_carpeta_compras, arch))
            lista_dataframes.append(df_temporal)
    return lista_dataframes

uso_lector = lector_compras()
df_consolidado = pd.concat(uso_lector, ignore_index = True)
#EL problema fue la cuenta de los numeros de caracteres para poder establccer el varchar()
#se establceio la funcion de abajo para poder ver mas exolicitamente los valores que tenian
#cada campo, com esto o bien podermos cargarlos como estan fijando lo valores o cambiando
#los valores para poder hacer una gestion mejor
analisis_de_caracteres = df_consolidado.map(lambda x : len(str(x))).agg(['max','min']).T
print (analisis_de_caracteres)
df_consolidado.to_csv("historico_consolidado_compras.csv", index = False)









'''
establecemos el tipo de cmabio en 3.8 para la conversion de los datos en dolares, el cambio de los datos de dolares a soles e hizo
automaticament y se cambio los simbolos de los dolares a soles para poder analizar en sql, el uso de los datos debe de fijarse en un
limite de caracters para poder hacer las cosas
 - Falta delimitar y supervisar los datos de las variables para poder hacer un mejor uso y comunicacion con la base de daos
 - el uso de sql no delimita el uso de la variables para su uso, necesitamos determeinar el numero maximo de caracteres por columnas
 para poder registrar los reistros de maera normal y que no tenga problemas en el us de la scosa que se peden hacer
'''

#Definicion y datos generales, definicion de los parametros y uso de los mismo de una u otra manera

'''
Para el uso de las funciones y la interfazz con el sql tengo que sacar en numero de caracters de lo cuales puedo tener
en cda columna. De esa manera se puede clasificar y enviarlos, la columna sku_maestro es la que tiene el mayor problema, 
como esta, no se puede usar directamente en sql para el registro de los productos y 
el mismo se tiene que limiatr a los caracteres que tiene
para poder ser usados en sql sin ningun tipo de problema.

'''

#el uso de leng y simiares es l mejor opcion




'''
Falta el uso de comandos y similares para usar joins en los cuales se pueda consusltar y agragar conuntos de datos
de los cuales se pueda actualizar los datos que se han puesto dentro del mismo
como el costo base, en caso no se pueda poner estos pdemos hacer una consulta dax de la cual de pone el 70% de precio base y 
se tomaria como el costo total, siendo el precio base el 30% de ganancia sobre el cual se aplica directamente
'''