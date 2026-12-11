import os, csv

CSV_COLUMNS = ["type", "poland", "evil", "gondor", "arnor", "eriador", "dale", "high", "woodland",
               "lorien", "dwarves", "mordor", "misty", "gundabad", "rhun", "harad", "rohan", "isengard",
               "poland elite", "evil elite", "gondor elite", "arnor elite", "eriador elite", "dale elite", "high elite", "woodland elite",
               "lorien elite", "dwarves elite", "mordor elite", "misty elite", "gundabad elite", "rhun elite", "harad elite", "rohan elite", "isengard elite"]

MOUNTAIN_RULES = ["axe", "2haxe", "hammer", "2hhammer", "heavy armour", "throwaxe"]
FOREST_RULES = ["bow", "axe", "spear", "light armour", "throwaxe", "javelin"]
RURAL_RULES = ["pike", "spear"]
GRASSLAND_RULES = [ "bayonet", "sword", "crossbow" ]
HILLS_RULES = ["axe", "light armour", "throwaxe"]
RIVERSIDE_RULES = ["javelin", "spear"]
STEPPES_RULES = [ "bow", "shield", "horse", "heavy horse", "armoured horse"]
COAST_RULES = ["javelin", "sword", "no armour"]
DESERT_RULES = [ "spear", "light armour" ]

UNTRAINED = [ "no", "militia", "recruit", "page" ]
TRAINED = [ "watchman", "soldier", "squire"]
HIGHLY_TRAINED = [ "guard", "varangian", "veteran", "praetorian", "knight", "elite" ]


class stat_calculator():

    def __init__(self):
        self.multiplier = 0
        self.modifiers = []
        self.attack = None
        self.charge = None
        self.armour = None
        self.skill = None
        self.shield = None
        self.morale = None
        os.remove(os.path.dirname(os.path.abspath(__file__)) + "\\CalculatedStats.csv")

    def get_file_csv(self):
        path = os.path.dirname(os.path.abspath(__file__)) + "\\UnitList.csv"
        file_object = open(path)
        reader = csv.reader(file_object)
        self.writeToFile("type, attack, charge, armour, skill, shield, morale, discipline, training \n")

        for row in reader:

            if(row[0] == "type"):
                continue

            print(row[0])
            self.modifiers = []
            self.attack = 5
            self.charge = 5
            self.armour = 5
            self.skill = 5
            self.shield = 5
            self.morale = 8
            self.training = "untrained"
            self.discipline = "low"
            self.multiplier = CSV_COLUMNS.index(row[1])
            for column in row:
                self.modifiers.append(column)
            self.get_modifier_values()
            self.writeToFile(row[0] + ", " + str(round(self.attack, 0)) + ", " + str(round(self.charge, 0)) + ", "
                             + str(round(self.armour, 0)) + ", " + str(round(self.skill, 0)) + ", " + str(round(self.shield))
                             + ", " + str(self.morale) + ", " + self.discipline + ", " + self.training + "\n")
        file_object.close()

    def get_modifier_values(self):
        path = os.path.dirname(os.path.abspath(__file__)) + "\\Modifiers.csv"
        multiplier_path = os.path.dirname(os.path.abspath(__file__)) + "\\Multipliers.csv"
        file_object = open(path, mode='r')
        multiplier_object = open(multiplier_path, mode='r')
        multiplier_reader = csv.reader(multiplier_object)
        reader = csv.reader(file_object)
        multiplier_val = 1
        for row in reader:
            for modifier in self.modifiers:
                multiplier_val = 1
                multiplier_object.seek(0)
                for multiplier in multiplier_reader:
                    if multiplier[0] == modifier:
                        multiplier_val = multiplier[self.multiplier]
                        break
                if row[0] == modifier:
                    if int(row[1]) > 0:
                        if (modifier == "forest"):
                            if any(i in self.modifiers for i in FOREST_RULES):
                                self.attack += int(row[1]) * float(multiplier_val)
                            else:
                                pass
                        elif (modifier == "mountains"):
                            if any(i in self.modifiers for i in MOUNTAIN_RULES):
                                self.attack += int(row[1]) * float(multiplier_val)
                            else:
                                pass
                        elif (modifier == "hills"):
                            if any(i in self.modifiers for i in HILLS_RULES):
                                self.attack += int(row[1]) * float(multiplier_val)
                            else:
                                pass
                        elif (modifier == "riverside"):
                            if any(i in self.modifiers for i in RIVERSIDE_RULES):
                                self.attack += int(row[1]) * float(multiplier_val)
                            else:
                                pass
                        elif (modifier == "grasslands"):
                            if any(i in self.modifiers for i in GRASSLAND_RULES):
                                self.attack += int(row[1]) * float(multiplier_val)
                            else:
                                pass
                        elif (modifier == "coast"):
                            if any(i in self.modifiers for i in COAST_RULES):
                                self.attack += int(row[1]) * float(multiplier_val)
                            else:
                                pass
                        elif (modifier == "desert"):
                            if any(i in self.modifiers for i in DESERT_RULES):
                                self.attack += int(row[1]) * float(multiplier_val)
                            else:
                                pass
                        elif (modifier == "steppes"):
                            if any(i in self.modifiers for i in STEPPES_RULES):
                                self.attack += int(row[1]) * float(multiplier_val)
                            else:
                                pass
                        elif (modifier == "rural"):
                            if any(i in self.modifiers for i in RURAL_RULES):
                                self.attack += int(row[1]) * float(multiplier_val)
                            else:
                                pass
                        else:
                            self.attack += int(row[1]) * float(multiplier_val)
                    else:
                        self.attack += int(row[1])

                    if int(row[2]) > 0:
                        if (modifier == "hills"):
                            if any(i in self.modifiers for i in HILLS_RULES):
                                self.charge += int(row[1]) * float(multiplier_val)
                            else:
                                pass
                        if (modifier == "desert"):
                            if any(i in self.modifiers for i in DESERT_RULES):
                                self.charge += int(row[1]) * float(multiplier_val)
                            else:
                                pass
                        elif (modifier == "steppes"):
                            if any(i in self.modifiers for i in STEPPES_RULES):
                                self.charge += int(row[1]) * float(multiplier_val)
                            else:
                                pass
                        else:
                            self.charge += int(row[2]) * float(multiplier_val)
                    else:
                        self.charge += int(row[2])

                    if int(row[3]) > 0:
                        if (modifier == "hills"):
                            if any(i in self.modifiers for i in HILLS_RULES):
                                self.armour += int(row[1]) * float(multiplier_val)
                            else:
                                pass
                        elif (modifier == "mountains"):
                            if any(i in self.modifiers for i in MOUNTAIN_RULES):
                                self.armour += int(row[1]) * float(multiplier_val)
                            else:
                                pass
                        elif (modifier == "desert"):
                            if any(i in self.modifiers for i in DESERT_RULES):
                                self.armour += int(row[1]) * float(multiplier_val)
                            else:
                                pass
                        else:
                            self.armour += int(row[3]) * float(multiplier_val)
                    else:
                        if modifier == "coast":
                            if any(i in self.modifiers for i in COAST_RULES):
                                self.armour += int(row[3])
                            else:
                                pass
                        elif modifier == "steppes":
                            if any(i in self.modifiers for i in STEPPES_RULES):
                                self.armour += int(row[3])
                            else:
                                pass
                        else:
                            self.armour += int(row[3])

                    if int(row[4]) > 0:
                        if (modifier == "grasslands"):
                            if any(i in self.modifiers for i in HILLS_RULES):
                                self.skill += int(row[1]) * float(multiplier_val)
                            else:
                                pass
                        elif (modifier == "riverside"):
                            if any(i in self.modifiers for i in RIVERSIDE_RULES):
                                self.skill += int(row[1]) * float(multiplier_val)
                            else:
                                pass
                        elif (modifier == "coast"):
                            if any(i in self.modifiers for i in COAST_RULES):
                                self.skill += int(row[1]) * float(multiplier_val)
                            else:
                                pass
                        else:
                            self.skill += int(row[4]) * float(multiplier_val)
                    else:
                        if modifier == "mountains":
                            if any(i in self.modifiers for i in MOUNTAIN_RULES):
                                self.skill += int(row[4])
                            else:
                                pass
                        else:
                            self.skill += int(row[4])

                    if int(row[5]) > 0:
                        if (modifier == "steppes"):
                            if any(i in self.modifiers for i in STEPPES_RULES):
                                self.shield += int(row[1]) * float(multiplier_val)
                            else:
                                pass
                        else:
                            self.shield += int(row[5]) * float(multiplier_val)
                    else:
                        if modifier == "riverside":
                            if any(i in self.modifiers for i in RIVERSIDE_RULES):
                                self.shield += int(row[4])
                            else:
                                pass
                        else:
                            self.shield += int(row[4])

                    self.morale += int(row[6])
                    self.git_discipline_y_training()
                    break

        self.git_gudder_stats()

    def git_discipline_y_training(self):
        if any(i in self.modifiers for i in UNTRAINED):
            self.training = "untrained"
        if any(i in self.modifiers for i in TRAINED):
            self.training = "trained"
        if any(i in self.modifiers for i in HIGHLY_TRAINED):
            self.training = "highly_trained"

        if self.morale > 8:
            self.discipline = "normal"
        else:
            self.discipline = "low"

        if self.discipline == "normal":
            if self.training == "highly_trained":
                self.discipline = "disciplined"
            elif self.training == "untrained":
                self.discipline = "impetuous"

        if self.discipline == "low":
            if self.training == "highly_trained":
                self.discipline = "normal"
            elif self.training == "trained":
                self.discipline = "impetuous"
            elif self.training == "untrained":
                self.discipline = "low"

    def git_gudder_stats(self):
        while self.attack < 1:
            self.attack += 3
        while self.charge < 0:
            self.charge += 3
        while self.armour < 1:
            self.armour += 3
        while self.skill < 0:
            self.skill += 3
        while self.morale < 0:
            self.morale += 3

        if self.modifiers.__contains__("shield") or self.modifiers.__contains__("big shield"):
            while self.shield < 0:
                self.shield += 3

    def writeToFile(self, unit):
        path = os.path.dirname(os.path.abspath(__file__)) + "\\CalculatedStats.csv"
        file_object = open(path, mode='a')
        file_object.write(unit)

if __name__ == '__main__':
    SC = stat_calculator()
    stat_calculator.get_file_csv(SC)
