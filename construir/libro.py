"""Lectura de libros xlsx grandes con la biblioteca estándar: solo valores, hoja por hoja y por trozos, sin cargarla entera."""
import html
import re
import zipfile

CELDA = re.compile(rb'<c r="([A-Z]+)\d+"([^>]*?)(?:/>|>(?:<f>.*?</f>)?(?:<v>(.*?)</v>)?</c>)')


def completo(ruta):
    """Falla si el fichero no es un libro xlsx entero (un zip a medias no tiene índice)."""
    if not zipfile.is_zipfile(ruta):
        raise ValueError('el fichero descargado no es un libro xlsx completo')


class Libro:
    def __init__(self, ruta):
        self.z = zipfile.ZipFile(ruta)
        lee = lambda parte: self.z.read(parte).decode()
        destino = {}
        for r in re.findall(r'<Relationship [^>]*>', lee('xl/_rels/workbook.xml.rels')):
            destino[re.search(r'\bId="([^"]+)"', r).group(1)] = re.search(r'\bTarget="([^"]+)"', r).group(1)
        self.hojas = {html.unescape(n): 'xl/' + destino[i].removeprefix('/xl/')
                      for n, i in re.findall(r'<sheet [^>]*?name="([^"]+)"[^>]*?r:id="([^"]+)"', lee('xl/workbook.xml'))}
        self.textos = [html.unescape(''.join(re.findall(r'<t[^>]*>(.*?)</t>', si, re.S)))
                       for si in re.findall(r'<si>(.*?)</si>', lee('xl/sharedStrings.xml'), re.S)]

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.z.close()

    def modificado(self):
        """Fecha de la última modificación (AAAA-MM-DD) que lleva el propio libro."""
        return re.search(r'<dcterms:modified[^>]*>(\d{4}-\d{2}-\d{2})', self.z.read('docProps/core.xml').decode()).group(1)

    def filas(self, hoja):
        """Filas de la hoja sin interpretar; valores() y primero() las leen."""
        resto = b''
        with self.z.open(self.hojas[hoja]) as f:
            for b in iter(lambda: f.read(1 << 24), b''):
                trozos = (resto + b).split(b'</row>')
                resto = trozos.pop()
                yield from trozos

    def _valor(self, atributos, v):
        return self.textos[int(v)] if b't="s"' in atributos else float(v)

    def valores(self, fila):
        """{columna: número o texto} de una fila, sin las celdas vacías."""
        out = {}
        for col, atributos, v in CELDA.findall(fila):
            if v:
                x = self._valor(atributos, v)
                if x != '':
                    out[col.decode()] = x
        return out

    def primero(self, fila):
        """Valor de la primera celda, para descartar filas sin leerlas enteras; None si no tiene."""
        m = CELDA.search(fila)
        return self._valor(m.group(2), m.group(3)) if m and m.group(3) else None
