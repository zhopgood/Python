#used for method to read from pokemon data file
import json

class Pokemon:

    #constructor to create object with necessary parameters
    def __init__(self, name, type, attack, defense, hp, speed, moves):
        self.name = name
        self.type = type
        self.attack = attack
        self.defense = defense
        self.hp = hp
        self.speed = speed
        self.moves = moves

    #optional function displaying stats of pokemon 
    def displayInformation(self):
        print(f"Name: {self.name}")
        print(f"Type: {self.type}")
        print(f"Attack: {self.attack}")
        print(f"Defense: {self.defense}")
        print(f"HP: {self.hp}")
        print(f"Speed: {self.speed}")
        print(f"Moves: {self.moves}")

    #function to load in from pokemon CSV given the file name
    def loadPokemonData(fileName):

        #opens file in read mode, where it loads information into data file variable
        with open(fileName, "r") as file:
            dataFile = json.load(file)

        #creates to store pokemon from file info
        pokemonOptions = {}

        #loops through for each pokemon in the json file, initalized and stored
        for pokemon in dataFile.values():
            pokemonOption = Pokemon(pokemon["name"], pokemon["type"], pokemon["attack"],
                                    pokemon["defense"], pokemon["hp"], pokemon["speed"],
                                    pokemon["moves"])
            pokemonOptions[pokemonOption.name] = pokemonOption

        #returns collection of pokemon from file, used to pick out client choices
        return pokemonOptions

    #function used to generate a string showing display of move options of pokemon
    def pokemonMoveSetDisplay(self):
        moveSetDisplay = ""
        i = 1
        for key in self.moves:
            moveSetDisplay += key
            moveSetDisplay += " |"
        moveSetDisplay += "\n"

        return moveSetDisplay