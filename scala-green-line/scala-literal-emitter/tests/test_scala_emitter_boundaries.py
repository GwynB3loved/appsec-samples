"""Independent-review addition: BMP boundary, C1 endpoint and validation priority."""
import socket
import unittest
from scala_literal import scala_emitter as S


def _no_socket(*args, **kwargs):
    raise RuntimeError("network_disabled_in_tests")


socket.socket=socket.create_connection=_no_socket


class ScalaEmitterBoundaryTests(unittest.TestCase):
    def test_upper_bmp_unit(self):
        label="[C4-ffff] "
        outcome=None;value=None
        try:value=S.literal(chr(0xffff))
        except Exception as error:outcome=(type(error).__name__,str(error))
        self.assertIsNone(outcome,label+"accepted BMP noncharacter")
        self.assertEqual(value,'"'+chr(92)+'uffff"',label+"four lower-case digits at U+FFFF")

    def test_c1_endpoint(self):
        label="[C4-c1-end] "
        for codepoint in range(0x7f,0xa0):
            with self.subTest(codepoint=codepoint):
                outcome=None
                try:S.literal(chr(codepoint))
                except Exception as error:outcome=(type(error).__name__,str(error))
                self.assertEqual(outcome,("ValueError","scala_control_character"),label+"every C1 control refused")

    def test_validation_order(self):
        label="[C4-validation-order] "
        for points in ((0,0xd800),(0xdfff,0x9f)):
            with self.subTest(points=points):
                outcome=None
                try:S.literal(''.join(map(chr,points)))
                except Exception as error:outcome=(type(error).__name__,str(error))
                self.assertEqual(outcome,("ValueError","scala_lone_surrogate"),label+"surrogate check precedes controls")


if __name__=="__main__":unittest.main(verbosity=2)
