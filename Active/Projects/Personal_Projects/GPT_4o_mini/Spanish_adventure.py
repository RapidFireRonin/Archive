# La Aventura Española

def mostrar_ayuda():
    print("\nComandos disponibles:")
    print("- mirar alrededor")
    print("- ir [norte/sur/este/oeste]")
    print("- tomar [objeto]")
    print("- usar [objeto]")
    print("- abrir [objeto]")
    print("- inventario")
    print("- ayuda")
    print("- salir")

def entrada():
    print("\nEstás en la entrada de una antigua mansión.")
    print("Hay una puerta al norte que está cerrada.")
    if "llave" not in inventario:
        print("Ves una llave brillante en el suelo.")

def pasillo():
    print("\nEstás en un pasillo oscuro y estrecho.")
    print("Hay una puerta al norte y la entrada al sur.")

def habitacion():
    print("\n¡Has entrado en la habitación secreta!")
    print("Encuentras un cofre lleno de oro. ¡Has ganado el juego!")

# Estado del juego
ubicacion = "entrada"
inventario = []

print("¡Bienvenido a La Aventura Española!")
mostrar_ayuda()

while True:
    if ubicacion == "entrada":
        entrada()
    elif ubicacion == "pasillo":
        pasillo()
    elif ubicacion == "habitacion":
        habitacion()
        break
    else:
        print("Ubicación desconocida.")
        break

    comando = input("\n¿Qué quieres hacer? ").lower()

    if comando == "salir":
        print("¡Gracias por jugar! Hasta luego.")
        break
    elif comando == "ayuda":
        mostrar_ayuda()
    elif comando == "mirar alrededor":
        if ubicacion == "entrada":
            entrada()
        elif ubicacion == "pasillo":
            pasillo()
    elif comando.startswith("ir "):
        direccion = comando[3:]
        if ubicacion == "entrada" and direccion == "norte":
            print("La puerta está cerrada. Necesitas abrirla primero.")
        elif ubicacion == "pasillo" and direccion == "norte":
            print("La puerta está cerrada con llave.")
        elif ubicacion == "pasillo" and direccion == "sur":
            ubicacion = "entrada"
        elif ubicacion == "entrada" and direccion == "sur":
            print("No puedes ir más al sur.")
        elif ubicacion == "pasillo" and direccion == "este":
            print("No hay nada al este.")
        else:
            print("No puedes ir en esa dirección.")
    elif comando.startswith("tomar "):
        objeto = comando[6:]
        if ubicacion == "entrada" and objeto == "llave" and "llave" not in inventario:
            print("Has tomado la llave.")
            inventario.append("llave")
        else:
            print("No puedes tomar eso.")
    elif comando.startswith("abrir "):
        objeto = comando[6:]
        if ubicacion == "entrada" and objeto == "puerta":
            if "llave" in inventario:
                print("Usas la llave para abrir la puerta.")
                ubicacion = "pasillo"
            else:
                print("Necesitas una llave para abrir la puerta.")
        elif ubicacion == "pasillo" and objeto == "puerta":
            print("La puerta está cerrada con llave desde el otro lado.")
        else:
            print("No puedes abrir eso.")
    elif comando == "inventario":
        if inventario:
            print("Tienes: " + ", ".join(inventario))
        else:
            print("No tienes ningún objeto.")
    else:
        print("No entiendo ese comando. Escribe 'ayuda' para ver los comandos disponibles.")

print("\n¡Juego terminado! Gracias por jugar.")
