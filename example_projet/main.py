# point d'entrée de l'exemple de projet
import os
import requests
from config import SUPPORTED_FORMATS
from utils import helpers
from models.user import User


def main():
    # lance le traitement principal
    user = User("alice")
    print(helpers.greet(user.name))
    print(os.getcwd())
    return 0


if __name__ == "__main__":
    main()