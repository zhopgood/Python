#used to set class threading condition to do syncing
import threading

#used for random aspect of move damage output
import random

#used to read type effectiveness
import json

class Battle:

    #initializes using selected pokemon
    def __init__(self, pokemon1, pokemon2):

        #sets pokemon and a dict for their move choices (used to track count)
        self.pokemon1 = pokemon1
        self.pokemon2 = pokemon2
        self.moveChoices = {}

        #variables used to help sync clients together
        self.threadCondition = threading.Condition()
        self.turnFinished = False
        self.completedClients = 0

        #manage ending battle conditions
        self.battleOver = False
        self.forfeitedPlayer = 0

    #returns player number of faster pokemon (first to execute move each turn)
    def faster_pokemon(self):
        
        if self.pokemon1.speed >= self.pokemon2.speed:
            firstMove = 1
        elif self.pokemon2.speed > self.pokemon1.speed:
            firstMove = 2

        return firstMove

    #returns player number of slower pokemon (second to execute move each turn)
    def slower_pokemon(self):

        if self.pokemon1.speed <= self.pokemon2.speed:
            secondMove = 1
        elif self.pokemon2.speed < self.pokemon1.speed:
            secondMove = 2

        return secondMove

    #function that uses attacker, defender, and move info to find damage multiplier
    def find_type_effectiveness(self, defender, attacker, move):

        #finds the type of defender (one being damaged) and the move type
        defenderType = defender.type
        moveType = attacker.moves[move]["type"]

        #opens file in read mode, where it loads information into data file variable
        with open("typeeffectiveness.json", "r") as file:
            dataFile = json.load(file)

        #default multiply by 1, searches type in file and updates for matching key
        damageMultiplier = 1
        for pokemonType in dataFile.keys():

            #once type in file matches the type of defender, searches for move type
            if pokemonType == defenderType:

                #finds type of move and effectiveness on defender to determine multiplier
                for type in dataFile[pokemonType].keys():
                    if type == moveType:
                        damageMultiplier = dataFile[pokemonType][type]

        return damageMultiplier
    
    #used to have each playerNumber and their selected attack to do damage on opponent
    def attack(self, playerNumber, attack):

        damageRandomMultiplier = random.uniform(0.5, 1.5)
        
        #sets player 1 as the attacker
        if playerNumber == 1:
            
            attacker = self.pokemon1
            defender = self.pokemon2

            #sets attack to use as the user entry (gets power + type)
            move = attacker.moves[attack]
            moveEffectivenessMultiplier = self.find_type_effectiveness(defender, attacker, attack)

            #calculates damage to deal based on initial calcualtion, then added multipliers
            damage = ((move["power"] * attacker.attack) / defender.defense) 
            damage *= moveEffectivenessMultiplier
            damage *= damageRandomMultiplier

            #rounds damage and subtracts it from defender
            damage = round(damage)
            defender.hp -= damage

            #updates defender hp with the damage done
            self.pokemon2.hp = defender.hp

        #sets player 2 as the attacker
        elif playerNumber == 2:

            attacker = self.pokemon2
            defender = self.pokemon1

            #sets attack to use as the user entry (gets power + type)
            move = attacker.moves[attack]
            moveEffectivenessMultiplier = self.find_type_effectiveness(defender, attacker, attack)

            #finds value of damage based on pokemon stats, along with move effect and randomness
            damage = (move["power"] * attacker.attack) / defender.defense
            damage *= moveEffectivenessMultiplier
            damage *= damageRandomMultiplier

            #rounds damage and subtracts it from defender
            damage = round(damage)
            defender.hp -= damage

            #updates defender hp with the damage done
            self.pokemon1.hp = defender.hp

        #returns damage for main program to use/display
        return damage

    #used to check if either pokemon is fainted (to end battle)
    def check_fainted_status(self):

        #default value of 0 (no one fainted/lost)
        loser = 0

        #if one of the pokemon is fainted (0 hp or below), ensures 0 hp and sets loser number
        if (self.pokemon1.hp <= 0):
            self.pokemon1.hp = 0
            loser = 1
        elif (self.pokemon2.hp <= 0):
            self.pokemon2.hp = 0 
            loser = 2

        #returns index used to determine losing status
        return loser


