import os
import numpy as np
import requests


if __name__ == "__main__":
    url="https://www.random.org/integers/?num=100&min=0&max=1&col=1&base=10&format=plain&rnd=new"
    resp = requests.get(url)
    random_numbers = [int(x) for x in resp.text.splitlines()]
    print(random_numbers)