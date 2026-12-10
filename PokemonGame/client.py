#Programmer Name: Zachary Hopgood
#This is code to handle a client connecting and playing a 1v1 pokemon game concurrently with
#a server. It is currently set up to run locally on the host machine with its IP address.

#RUN INSTRUCTIONS: navigate to the file directory and do "py server.py" first to start the server.
#Use separate windows to run "py client.py" to run each client, which is then available to connect
#with each other and play 1v1 battles.

#imports object for pokemon type and also socket for network functionality
from pokemon import Pokemon
import socket

#NETWORK CONNECTIVITY
######################################################################################################
HEADER = 64 # message size template in bytes
PORT = 6767 # port of server to connect to
FORMAT = 'utf-8' #used to encode/decode messages to bytes before sending
SERVER = socket.gethostbyname(socket.gethostname()) #ip of server (uses get host as default to run)
ADDRESS = (SERVER, PORT) #tuple used to store pairing of IP address and port to use
######################################################################################################

#MESSAGING FUNCTIONS
##################################################################################
#method to send message to server
def send_message(msg):

    #encodes message into byte with format
    message = msg.encode(FORMAT)

    #length of message taken
    msg_length = len(message)

    #encodes int length value to bytes as a string
    send_length = str(msg_length).encode(FORMAT)

    #pads length of message using difference of msg length and header size, filled with extra bytes
    send_length += b' ' * (HEADER - len(send_length))

    #sends length, then message to the server to receive
    client.send(send_length)
    client.sendall(message)

#method to receive messages from the server
def receive_message():

    msg_length = client.recv(HEADER).decode(FORMAT)

    #if message length exists
    if msg_length:

        #converts received string to an int to use in receiving message
        msg_length = int(msg_length)

        #receives message of indicated length, decoding to string
        msg = client.recv(msg_length).decode(FORMAT)

        return msg
##################################################################################

#function to check if pokemon name is a valid option
def check_pokemon_input(userInput):

    #default to input doesnt match
    matchingPokemon = False

    #list used to store the 12 valid pokemon options in my program
    pokemonList = ["Alakazam", "Gengar", "Lapras", "Dragonite", "Jolteon", "Snorlax", "Chansey",
                   "Rhydon", "Machamp", "Arcanine", "Venusaur", "Blastoise"]

    #checks input for each pokemon option, returning true only if it matches
    for pokemon in pokemonList:
        if (userInput == pokemon):
            matchingPokemon = True
            print("MATCH FOUND!\n")

    #if no match found, returns this print and allows for reinput in main program
    if (matchingPokemon == False):
        print("No Match Found. Try again.\n")
    return matchingPokemon

#input validation for valid pokemon moves
def check_move_input(userInput, moveSet):

    #default not valid, set to valid if move matches the given pokemons moveset
    validMove = False
    for move in moveSet:
        if (userInput == move):
            validMove = True

    #message printed if it was not valid
    if (not validMove):
        print("Invalid move selected. Please try again.\n")

    return validMove

#functionality used for selection portion of program
def selection_process():

    #receives server message informing their player number
    notification = receive_message()
    print(notification)

    #receives string containing pokemon option names to display
    pokemonOptionDisplay = receive_message()
    print(pokemonOptionDisplay)
    
    #receives prompt to select pokemon, then sends their input to server
    prompt = receive_message()

    #while loop used to capitalize and use method to determine if pokemon input is valid
    validPokemon = False
    while (not validPokemon):
        selection = input(prompt).capitalize()
        validPokemon = check_pokemon_input(selection)

    #sends pokemon choice one validated
    send_message(selection)

    #receives selection notification method + info on who each selected
    print(receive_message())
    print(receive_message())

#functionality used for battle process of the program
def battle_process():

    #reads in moveset of selected pokemon (to ensure valid inputs)
    moveSet = []
    for i in range(0, 4):
        move = receive_message()
        moveSet.append(move)

    #receives message indicating the battle has begun
    battleStartMessage = receive_message()
    print(battleStartMessage)

    #enters loop that only ends once endBattle set to true
    endBattle = False
    while not endBattle:

        #receives prompts indicating options (1. Attack, 2. Forfeit)
        print(receive_message())
        print(receive_message())

        #while loop that ensures input is either 1 or 2 before sending to server
        validActionInput = False
        while (not validActionInput):
            actionMessage = input()

            #if input is not 1 or 2 (only options), prints message. Else, sets valid to true
            if (actionMessage == "1" or actionMessage == "2"):
                validActionInput = True
            else:
                print("Invalid action choice. Please enter either '1' or '2'.\n")
                
        #sends message indicating their action choice, then converted for internal use
        send_message(actionMessage)
        actionChoice = int(actionMessage)

        #handles functions if client decided to attack
        if actionChoice == 1:

            #prompts for specific attack to be chosen
            print("Choose Your Attack: \n")

            #displays the moveset options of the pokemon for the user to select
            moveSetDisplay = receive_message()
            print(moveSetDisplay)

            #inputs string of desired move and sends to server
            validMoveChoice = False

            #while loop that uses title to format input and continues receiving until valid move
            moveChoice = ""
            while (not validMoveChoice):
                moveChoice = input().title()
                validMoveChoice = check_move_input(moveChoice, moveSet)

            #sends move choice to server after it is validated
            send_message(moveChoice)

            #receives message indicating move notification staus
            moveStatusNotification = receive_message()

            #if waiting for opponent or they already moved, prints.
            print(moveStatusNotification)

            #if other client forfeit, server sent this message and can terminate on client side
            if (moveStatusNotification == "\nOpponent Forfeited. You Win!\n"):
                endBattle = True
                break

            #if the other client did not already forfeit (battle continues)
            else:

                #used to determine and write out loser notification (for fainting)
                loser = receive_message()
                loser = int(loser)

                #if loser is not 0 (someone fainted), then prints fainting message
                if loser != 0:
                    print(receive_message())
                else:
                    loser = receive_message()
                    loser = int(loser)
                    if loser != 0:
                        print(receive_message())

                #receives message indicating damage dealt
                damageDealtNotification = receive_message()
                print(damageDealtNotification)

                #prints out message update on each pokemon on the field HP
                pokemon1HP = receive_message()
                pokemon2HP = receive_message()
                print(pokemon1HP)
                print(pokemon2HP)

                #receives string of loser from server, converted to determine message receiving
                loserExists = receive_message()
                loserExists = int(loserExists)

                #if a loser was determined, receives win/loss message, sets variable to end battle
                if loserExists != 0:
                    print(receive_message())
                    endBattle = True

        #if forfeit was selected, prints their forfeit message and ends loop
        elif actionChoice == 2:
            print(receive_message())
            endBattle = True


#creates socket object and connects to server using ADDRESS
client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
client.connect(ADDRESS)

#receives message indicating wait for opponent or immediate connection
connectionNotification = receive_message()
print(connectionNotification)

#calls function to handle selection code
selection_process()

#calls function to handle battle code
battle_process()
