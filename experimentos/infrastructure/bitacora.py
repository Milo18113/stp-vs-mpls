"""Bitácora: todo lo que se imprime y cada comando ejecutado, también a un archivo de texto."""

from pathlib import Path
from types import TracebackType
from typing import Self

from mininet.node import Node


class Bitacora:
    """Imprime en pantalla y guarda una copia en `ruta`.

    Args:
        ruta: Archivo de texto donde se guarda todo (se sobreescribe).
    """

    def __init__(self, ruta: Path) -> None:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        self.ruta = ruta
        self._archivo = ruta.open('w', encoding='utf-8')

    def __enter__(self) -> Self:
        return self

    def __exit__(self, tipo: type[BaseException] | None, error: BaseException | None,
                 traza: TracebackType | None) -> None:
        self.cerrar()

    def log(self, texto: str = '') -> None:
        """Imprime y guarda una línea."""
        print(texto, flush=True)
        self._archivo.write(texto + '\n')
        self._archivo.flush()

    def titulo(self, texto: str) -> None:
        """Encabezado de sección."""
        self.log('\n' + '=' * 72)
        self.log(texto)
        self.log('=' * 72)

    def ejecutar(self, nodo: Node, comando: str, mostrar: bool = True) -> str:
        """Ejecuta un comando dentro de un nodo de Mininet y lo deja registrado.

        Args:
            nodo: Host o switch donde corre el comando.
            comando: Línea de shell.
            mostrar: Si False, solo va al archivo y no a la pantalla.

        Returns:
            La salida del comando.
        """
        salida = nodo.cmd(comando)
        self._archivo.write(f'[{nodo.name}] $ {comando}\n{salida}')
        if salida and not salida.endswith('\n'):
            self._archivo.write('\n')
        self._archivo.flush()
        if mostrar:
            print(f'  [{nodo.name}] $ {comando}', flush=True)
            for linea in salida.strip().splitlines():
                print('        ' + linea, flush=True)
        return salida

    def guardar(self, texto: str) -> None:
        """Solo al archivo, sin imprimir (para salidas largas)."""
        self._archivo.write(texto if texto.endswith('\n') else texto + '\n')
        self._archivo.flush()

    def cerrar(self) -> None:
        """Cierra el archivo. Se puede llamar varias veces."""
        if not self._archivo.closed:
            self._archivo.close()
