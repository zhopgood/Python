#Programmer Name: Zachary Hopgood
#This is the server code to handle client connections and relaying updated game information
#to them. Currently set to run server on current host. battle.py used for central battle state.

#socket used for client/server connectivity, threading for concurrency and syncing
import socket
import threading

#pokemon class used to manage individual pokemon, battle for the game state
from pokemon import Pokemon
from battle import Battle

#NETWORK CONNECTIVITY DECLARATIONS
###########################################################################################
HEADER = 64 #for network communication message allowed size
FORMAT = 'utf-8' #encoding/decoding format
SERVER = socket.gethostbyname(socket.gethostname())
PORT = 6767 #port running the program and listening for client
ADDRESS = (SERVER, PORT)
server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.bind(ADDRESS)
###########################################################################################

#MESSAGING FUNCTIONS
##############################################################################################
#function to take connection to client and a message, sends length + msg to client to receive
def send_message(conn, msg):

    #encodes message into byte with format declared (utf-8)
    message = msg.encode(FORMAT)

    #length of message taken to help in sneding
    msg_length = len(message)

    #encodes int length value to bytes as a string
    send_length = str(msg_length).encode(FORMAT)

    #pads length of message using difference of msg length & header size, filled with extra bytes
    send_length += b' ' * (HEADER - len(send_length))

    #sends length, then message to the server to receive properly
    conn.send(send_length)
    conn.sendall(message)

#function that receives a message from a client given their connection
def receive_message(conn):

    #receives length of message from client, decoding it to use
    msg_length = conn.recv(HEADER).decode(FORMAT)

    #if message length exists (meaning there is a message)
    if msg_length:

        #converts received string to an int to use in receiving message
        msg_length = int(msg_length)

        #receives message of indicated length, decoding to string
        msg = conn.recv(msg_length).decode(FORMAT)

        #returns message to server that was received
        return msg

#function to send loser/winner result messages to the client
def send_results(players, loser):

    #uses loser player number set to determine who gets a win and who gets a loss message
    if loser == 1:
        send_message(players[1]["connection"], "You Lost. Thanks for playing.")
        send_message(players[2]["connection"], "You Win. Thanks for playing.")
    elif loser == 2:
        send_message(players[2]["connection"], "You Lost. Thanks for playing.")
        send_message(players[1]["connection"], "You Win. Thanks for playing.")
##############################################################################################

#handles starting server and accepting connections
def start_server():

    #prints start message and opens server to listen for connections
    print("Server has started!")
    server.listen()

    #runs in infinite loop to keep server up constantly in normal conditions
    while 1:

        #two connections (pass in both and can relay info to both)
        conn1, addr1 = server.accept()
        print("client1 accepted")
        send_message(conn1, "Connected to the server. Waiting for an opponent...")
        conn2, addr2 = server.accept()
        print("client2 accepted")
        send_message(conn2, "Waiting opponent found!")

        #creates thread for create client function using both client connection info
        thread = threading.Thread(target=create_client_thread, args=(conn1, addr1, conn2, addr2))

        #starts the thread 
        thread.start()

#method running after thread creation
def create_client_thread(conn1, address, conn2, address2):

    #event set to sync clients to ensure both pokemon selected before continuing
    bothPokemonSelected = threading.Event()

    #prints at start of thread operation (to have display of each connection on server)
    print(f"[NEW CONNECTION] Player 1 ({address}) has connected.")
    print(f"[NEW CONNECTION] Player 2 ({address2}) has connected.")

    #dictionary to associate a player with their pokemon (+ connection info)
    players = {
         1: {"connection": conn1, "pokemonSelection":None},
         2: {"connection": conn2, "pokemonSelection":None}
    }

    #loads pokemon options from the json file
    pokemonOptionList = Pokemon.loadPokemonData("pokemondata.json")

    #creates seperate thread to handle each separate player choice of pokemon
    player1Thread = threading.Thread(target=manage_player, args=(players, 1, bothPokemonSelected, pokemonOptionList))
    player2Thread = threading.Thread(target=manage_player, args=(players, 2, bothPokemonSelected, pokemonOptionList))

    #starts each thread, where it waits
    player1Thread.start()
    player2Thread.start()

    #sets event to wait, until manage_player sets the flag to resume operations
    bothPokemonSelected.wait()

    #prints out pokemon selections for confirmation (change to send to client!)
    print("Both selections made!")
    print(f"Player 1 chose {players[1]["pokemonSelection"]} and Player 2 chose {players[2]["pokemonSelection"]}.")

    #notification send after both lock in a selection
    selectionNotification = (f"Player 1 chose {players[1]["pokemonSelection"]} and Player 2 chose {players[2]["pokemonSelection"]}.\n")
    send_message(conn1, selectionNotification)
    send_message(conn2, selectionNotification)

    #stores pokemon selection from client to respective pokemon object
    pokemon1 = pokemonOptionList[players[1]["pokemonSelection"]]
    pokemon2 = pokemonOptionList[players[2]["pokemonSelection"]]

    #sends moves of given pokemon for verification in client
    for move in pokemon1.moves:
        send_message(conn1, move)
    for move in pokemon2.moves:
        send_message(conn2, move)

    #modifies global battle variable to store shared class (to manage battle state)
    battle = Battle(pokemon1, pokemon2)

    #threads to branch into function controlling the main battle of the program
    player1Thread = threading.Thread(target=manage_battle_state, args=(players, 1, pokemon1, pokemon2, battle))
    player2Thread = threading.Thread(target=manage_battle_state, args=(players, 2, pokemon1, pokemon2, battle))

    #starts each thread, where it waits till the battle end
    player1Thread.start()
    player2Thread.start()

    #allows each player to finish before closing starts
    player1Thread.join()
    player2Thread.join()

    #closes current connection at very end after battle thread ends
    conn1.close()
    conn2.close()
        
#handles the selection phase for each individual client
def manage_player(players, playerNumber, bothPokemonSelected, pokemonOptionList):

    #assigns connection to input/output with individual server
    conn = players[playerNumber]["connection"]

    #message to inform which player the client is
    send_message(conn, f"You are Player {playerNumber}.")

    #goes through pokemon list and concats their names
    pokemonDisplay = "\nPokemon Options: "
    for pokemon in pokemonOptionList:
        pokemonDisplay += pokemon
        pokemonDisplay += " "

    #sends pokemon name display back to client
    send_message(conn, pokemonDisplay)
    
    #gets pokemon selection choice from the client, stores name into their player dictionary
    send_message(conn, "\nPlease enter your Pokemon Choice: ")
    pokemonSelection = receive_message(conn)
    players[playerNumber]["pokemonSelection"] = pokemonSelection

    #message output indicating wait for first to submit, second gets notice both already complete
    if (players[1]["pokemonSelection"] == None) or (players[2]["pokemonSelection"] == None):
        send_message(conn, "\nWaiting for opponent to select their pokemon...\n")
    else:
        send_message(conn, "\nOpponent selection already finished.\n")

    #sets the threading event flag once both clients fill out the players dictionary
    if (players[1]["pokemonSelection"] != None) and (players[2]["pokemonSelection"] != None):
        bothPokemonSelected.set() #allows program to continue into the battle of main program
 

battle = None #initializes battle state to manage in thread

#main threads to manage battle (given players with their numbers and selected Pokemon)
def manage_battle_state(players, playerNumber, pokemon1, pokemon2, battle):

    #sets connection of specific thread to the player who entered the thread
    conn = players[playerNumber]["connection"]

    #initial message send at start of battle before looping
    send_message(conn, "-----------------------------------\nBATTLE BEGIN!\n"
    "-----------------------------------")
    
    #continues game battle functions until a winner is decided (battleOver set to true)
    while (not battle.battleOver):

        #prompts and receives user decision (to attack or give up battle)
        send_message(conn, "1. Attack")
        send_message(conn, "2. Forfeit\n")
        
        actionChoice = receive_message(conn)
        actionChoice = int(actionChoice)

        #if statements to print out moves to choose from or instantly end battle (forfeit)
        if actionChoice == 1 and playerNumber == 1:
            moveSetDisplay = pokemon1.pokemonMoveSetDisplay()
            send_message(conn, moveSetDisplay)
        elif actionChoice == 1 and playerNumber == 2:
            moveSetDisplay = pokemon2.pokemonMoveSetDisplay()
            send_message(conn, moveSetDisplay)

        #handles client choosing to forfeit (2)
        elif actionChoice == 2:

            #sets variable determing they forfeit
            battle.forfeitedPlayer = playerNumber
            send_message(conn, "You have FORFEITED.")

            #sets condition to end battle loop to true and breaks out of current loop
            battle.battleOver = True
            break

        #receives specific move choice from client, storing in dict to track for each player
        selectedAction = receive_message(conn)

        #condition used to sync move choices
        with battle.threadCondition:

            #sets move choice of user to their input move
            battle.moveChoices[playerNumber] = selectedAction

            #if player did not forfeit, prints normal waiting message
            if (battle.forfeitedPlayer == 0):

                #prints message for client waiting between moves
                if (len(battle.moveChoices) < 2):
                    send_message(conn, "\nWaiting for opponent to make their move...\n")
                else:
                    send_message(conn, "\nOpponent move was also made.\n")

                #notifies each client thread that they completed their choice
                battle.threadCondition.notify_all()
                
                #condition waits until both move choices are made and no forfeit attempt
                while len(battle.moveChoices) < 2: #and battle.forfeitedPlayer == 0:
                    battle.threadCondition.wait()
            else:

                #message that prints if other client already forfeit
                send_message(conn, "\nOpponent Forfeited. You Win!\n")
                battle.battleOver = True
                break

        #player 1 thread handles the main battle state logic
        loser = 0
        if playerNumber == 1:

            #uses battle state to determine first/second pokemon to execute their move
            firstMove = battle.faster_pokemon()
            secondMove = battle.slower_pokemon()  

            #does attack for faster pokemon
            damage = battle.attack(firstMove, battle.moveChoices[firstMove])

            #client message stores string output of result of damage dealt to send to client
            global clientMessage
            clientMessage = f"\n{players[firstMove]['pokemonSelection']} dealt {damage} damage.\n"

            #if either pokemon hp is <= 0, then their player number set to be the loser
            loser = battle.check_fainted_status()
            send_message(conn, str(loser))
            send_message(players[2]["connection"], str(loser))

            #if loser wasn't determined off of first move, executes next
            if (loser == 0):

                #writes out damage again, concat to same variable, then again checks loser
                damage = battle.attack(secondMove, battle.moveChoices[secondMove])
                clientMessage += f"\n{players[secondMove]['pokemonSelection']} dealt {damage} damage.\n"

                #checks for a loser, sends info to client
                loser = battle.check_fainted_status()
                send_message(conn, str(loser))
                send_message(players[2]["connection"], str(loser))

                #if second move resulted in loser, sends related message and exits battle loop
                if loser == 1:
                    send_message(conn, f"Player1's {pokemon1.name} has fainted.")
                    send_message(players[2]["connection"], f"Player1's {pokemon1.name} has fainted.")
                    battle.battleOver = True
                elif loser == 2:
                    send_message(conn, f"Player2's {pokemon2.name} has fainted.")
                    send_message(players[2]["connection"], f"Player2's {pokemon2.name} has fainted.")
                    battle.battleOver = True

            #loser was player 1, sends related message and exits battle loop
            elif(loser == 1):
                send_message(conn, f"Player1's {pokemon1.name} has fainted.")
                send_message(players[2]["connection"], f"Player1's {pokemon1.name} has fainted.")
                battle.battleOver = True

            #loser was player 2, sends related message and exits battle loop
            elif(loser == 2):
                send_message(conn, f"Player2's {pokemon2.name} has fainted.")
                send_message(players[2]["connection"], f"Player2's {pokemon2.name} has fainted.")
                battle.battleOver = True

            #thread condition to only notify all and advance once each turn is finished
            with battle.threadCondition:
                battle.turnFinished = True
                battle.threadCondition.notify_all()

        #condition continues waiting until both turn finished.
        with battle.threadCondition:
            while battle.turnFinished != True:
                battle.threadCondition.wait()

        #sends damage dealt string to both clients from client one
        if playerNumber == 1:

            #sends damage dealt message to clients
            send_message(players[1]["connection"], clientMessage)
            send_message(players[2]["connection"], clientMessage)

            #sends hp updates to clients
            send_message(players[1]["connection"], f"Your {pokemon1.name} has {pokemon1.hp} HP remaining.\n")
            send_message(players[2]["connection"], f"Player 1's {pokemon1.name} has {pokemon1.hp} HP remaining.\n")
            send_message(players[1]["connection"], f"Player 2's {pokemon2.name} has {pokemon2.hp} HP remaining.\n")
            send_message(players[2]["connection"], f"Your {pokemon2.name} has {pokemon2.hp} HP remaining.\n")

            #send strips with loser number info
            send_message(players[1]["connection"], str(loser))
            send_message(players[2]["connection"], str(loser))

        #condition used to handle syncing clients before resetting varaibles
        with battle.threadCondition:

            #tracks each completed client using incrementing
            battle.completedClients += 1

            #once both clients complete the function, continues
            if battle.completedClients == 2:

                #resets important varaibles used in battle function to continue next loop
                battle.moveChoices.clear()
                clientMessage = ""
                battle.turnFinished = False
                battle.completedClients = 0
                battle.forfeitedPlayer = 0

                #notifies threads to advance at this point
                battle.threadCondition.notify_all()
            else:
                #waits if not both are done
                while (battle.completedClients != 0):
                    battle.threadCondition.wait()


        #when there was a loser found, uses player 1 to send results to both connected clients
        if loser != 0:
            if playerNumber == 1:
                send_results(players, loser)
            
#starts server
print("Server is starting...")
start_server()