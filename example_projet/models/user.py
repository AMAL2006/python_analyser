# modèle utilisateur simple

class User:
    # représente un utilisateur

    def __init__(self, name):
        self.name = name

    def to_dict(self):
        # retourne une représentation dict de l'utilisateur
        return {"name": self.name}