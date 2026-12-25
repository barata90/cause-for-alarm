"""Writes every page of the site from the numbers in data/.

python -m pages.build
"""

from . import checks, home, nusabi, requests, skills, today


def main():
    for p in (home, today, requests, checks, nusabi, skills):
        p.main()
    print("6 pages written")


if __name__ == "__main__":
    main()
