from collections import defaultdict, deque
# from numpy.f2py.auxfuncs import options
from operator import truediv

from bs4 import BeautifulSoup


class Tools():
    def hloubka_html_stromu(self, html_kod):
        """Vypočítá hloubku HTML stromu."""
        soup = BeautifulSoup(html_kod, 'html.parser')

        def _hloubka(element):
            if not hasattr(element, 'contents') or not element.contents:
                return 1
            potomci = [potomek for potomek in element.contents if hasattr(potomek, 'name')]
            if not potomci:
                return 1
            return 1 + max(_hloubka(potomek) for potomek in potomci)

        return _hloubka(soup.html) if soup.html else 0

    def prvky_nejvice_obsazene_vrstvy(self, html_kod):
        """Vrací seznam elementů z vrstvy s největším počtem elementů."""
        soup = BeautifulSoup(html_kod, 'html.parser')
        vrstvy = defaultdict(list)  # Slovník pro ukládání elementů v každé vrstvě

        def _prochazeni(element, hloubka):
            if hasattr(element, 'name'):
                vrstvy[hloubka].append(element)
                if hasattr(element, 'contents'):
                    for potomek in element.contents:
                        _prochazeni(potomek, hloubka + 1)

        _prochazeni(soup.html, 0) if soup.html else None

        if not vrstvy:
            return "HTML strom je prázdný."

        nejvetsi_hloubka = max(vrstvy,
                               key=lambda k: len(vrstvy[k]))  # zmena pro zjištění hloubky s největším počtem elementů
        elementy = vrstvy[nejvetsi_hloubka]

        return elementy, nejvetsi_hloubka

    def find_most_populated_level(self, root):
        if not root:
            return None

        # Fronta pro procházení stromu
        queue = deque([root])

        level = 0

        # Slovník pro uchování počtu uzlů na každé úrovni
        level_counts = {}

        while queue:
            # Počet uzlů na aktuální úrovni
            level_size = len(queue)
            # Uložení počtu uzlů pro tuto úroveň
            level_counts[level] = level_size

            # Projdi všechny uzly na aktuální úrovni
            for _ in range(level_size):
                # Odeber uzel z fronty
                node = queue.popleft()

                # Přidej levého potomka do fronty, pokud existuje
                if node.left:
                    queue.append(node.left)
                # Přidej pravého potomka do fronty, pokud existuje
                if node.right:
                    queue.append(node.right)

            # Přesuň se na další úroveň
            level += 1

        # Najdi úroveň s největším počtem uzlů
        most_populated_level = max(level_counts, key=level_counts.get)
        return most_populated_level

# level = find_most_populated_level(soup)
# hloubka = hloubka_html_stromu(data)
# d, prvky = prvky_nejvice_obsazene_vrstvy(data)
# print(hloubka)