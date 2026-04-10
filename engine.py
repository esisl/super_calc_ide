# -*- coding: utf-8 -*-
"""
Компилятор классического BASIC с нумерованными строками.
Пример:
    10 LET x = 5
    20 IF x > 0 THEN GOTO 40
    30 PRINT "Zero"
    40 PRINT x
    50 LET x = x - 1
    60 IF x >= 0 THEN GOTO 20
    70 END
"""

import re
from typing import Any, List, Tuple, Dict
import os
from PIL import Image
from pathlib import Path

# ======================
# 1. Токены
# ======================
LPAREN = 'LPAREN'   # (
RPAREN = 'RPAREN'   # )
COMMA = 'COMMA'     # ,
LET = 'LET'; PRINT = 'PRINT'; IF = 'IF'; THEN = 'THEN'
GOTO = 'GOTO'; GOSUB = 'GOSUB'; RETURN = 'RETURN'
IDENTIFIER = 'ID'; NUMBER = 'NUMBER'; STRING = 'STRING'
PLUS = 'PLUS'; MINUS = 'MINUS'
MUL = 'MUL'; DIV = 'DIV'; SEMI = 'SEMI'; EOF = 'EOF'
LESS = 'LESS'; GREATER = 'GREATER'; EQUAL = 'EQUAL'; NOT_EQUAL = 'NOT_EQUAL';
INPUT = 'INPUT'; INKEY = 'INKEY';
CUR = 'CUR';
SIN = 'SIN'; COS = 'COS';
AND = 'AND'; OR = 'OR'; NOT = 'NOT'; BITR = 'BITR'; BITL = 'BITL'

CLS = 'CLS'; LINE = 'LINE'; HLINE = 'HLINE'; VLINE = 'VLINE';
RECT = 'RECT'; FRECT = 'FRECT'; RRECT = 'RRECT';
CIRCLE = 'CIRCLE'; FCIRCLE = 'FCIRCLE'; TRIANGLE = 'TRIANGLE'; FTRIANGLE = 'FTRIANGLE';
TEXTCOLOR = 'TEXTCOLOR'; TEXTCOLORB = 'TEXTCOLORB'; TEXTSIZE = 'TEXTSIZE';
TONE = 'TONE'; PIN = 'PIN';

SHOW = 'SHOW'; IMAGE = 'IMAGE';
LOAD_MAP = 'LOAD_MAP'; GET_CELL = 'GET_CELL'; PUT_CELL = 'PUT_CELL'; AND = 'AND';

# ======================
# 2. Opcodes байт-кода
# ======================

LOAD_CONST = 0; LOAD_VAR = 1; STORE_VAR = 2
OP_ADD = 3; OP_SUB = 4; OP_MUL = 5; OP_DIV = 6
EQUAL_OP = 7; NOT_EQUAL_OP = 8; LESS_OP = 9; GREATER_OP = 10
PRINT_NUM = 11; PRINT_STRING = 12
JUMP_IF_FALSE = 13; JUMP = 14; CALL = 15; RET = 16; INPUT_OPCODE = 17; INKEY_OPCODE = 18;
CUR_OPCODE = 19;
SIN_OPCODE = 20; COS_OPCODE = 21
AND_OP = 44; OR_OP = 45; NOT_OP = 46; BITR_OP = 47; BITL_OP = 48

CLS_OP = 22; LINE_OP = 23; HLINE_OP = 24; VLINE_OP = 25; RECT_OP = 26; FRECT_OP = 27; RRECT_OP = 28;
CIRCLE_OP = 29; FCIRCLE_OP = 30; TRIANGLE_OP = 31; FTRIANGLE_OP = 32;
TEXTCOLOR_OP = 33; TEXTCOLORB_OP = 34; TEXTSIZE_OP = 35;
TONE_OP = 36; PIN_OP = 37; 

SHOW_OP = 38; IMAGE_OP = 39;
LOAD_MAP_OP = 40; GET_CELL_OP = 41; PUT_CELL_OP = 42; AND_OP = 43;

# ======================
# 3. Вспомогательные классы
# ======================

class Token:
    def __init__(self, type_: str, value: Any):
        self.type = type_
        self.value = value

    def __repr__(self):
        return f"Token({self.type}, {self.value})"

class AST: pass

class Number(AST):
    def __init__(self, token): self.value = token.value

class Variable(AST):
    def __init__(self, token): self.name = token.value

class StringLiteral(AST):
    def __init__(self, token): self.value = token.value

class BinOp(AST):
    def __init__(self, left, op, right):
        self.left, self.op, self.right = left, op, right

class BoolOp(AST):
    def __init__(self, left, op, right):
        self.left, self.op, self.right = left, op, right

class Assignment(AST):
    def __init__(self, var, expr): self.var, self.expr = var, expr

class PrintStmt(AST):
    def __init__(self, expr): self.expr = expr

class GotoStmt(AST):
    def __init__(self, line_number): self.line_number = line_number

class GosubStmt(AST):
    def __init__(self, line_number): self.line_number = line_number

class ReturnStmt(AST): pass

class IfStmt(AST):
    def __init__(self, condition, then_stmt):
        self.condition, self.then_stmt = condition, then_stmt
    
class InputStmt(AST):
    def __init__(self, var):
        self.var = var

class InkeyExpr(AST):
    pass  # без аргументов

class CurStmt(AST):
    def __init__(self, arg1, arg2):
        self.arg1 = arg1  # выражение для X
        self.arg2 = arg2  # выражение для Y

class SinExpr(AST):
    def __init__(self, arg):
        self.arg = arg  # выражение-аргумент

class CosExpr(AST):
    def __init__(self, arg):
        self.arg = arg  # выражение-аргумент

class ClsStmt(AST):
    def __init__(self, arg):
        self.arg = arg
class LineStmt(AST):
    def __init__(self, arg1, arg2, arg3, arg4, arg5):
        self.arg1 = arg1
        self.arg2 = arg2
        self.arg3 = arg3
        self.arg4 = arg4
        self.arg5 = arg5
class HlineStmt(AST):
    def __init__(self, arg1, arg2, arg3, arg4):
        self.arg1 = arg1
        self.arg2 = arg2
        self.arg3 = arg3
        self.arg4 = arg4
class VlineStmt(AST):
    def __init__(self, arg1, arg2, arg3, arg4):
        self.arg1 = arg1
        self.arg2 = arg2
        self.arg3 = arg3
        self.arg4 = arg4
class RectStmt(AST):
    def __init__(self, arg1, arg2, arg3, arg4, arg5):
        self.arg1 = arg1
        self.arg2 = arg2
        self.arg3 = arg3
        self.arg4 = arg4
        self.arg5 = arg5
class FrectStmt(AST):
    def __init__(self, arg1, arg2, arg3, arg4, arg5):
        self.arg1 = arg1
        self.arg2 = arg2
        self.arg3 = arg3
        self.arg4 = arg4
        self.arg5 = arg5
class RrectStmt(AST):
    def __init__(self, arg1, arg2, arg3, arg4, arg5, arg6):
        self.arg1 = arg1
        self.arg2 = arg2
        self.arg3 = arg3
        self.arg4 = arg4
        self.arg5 = arg5
        self.arg6 = arg6
class CircleStmt(AST):
    def __init__(self, arg1, arg2, arg3, arg4):
        self.arg1 = arg1
        self.arg2 = arg2
        self.arg3 = arg3
        self.arg4 = arg4
class FcircleStmt(AST):
    def __init__(self, arg1, arg2, arg3, arg4):
        self.arg1 = arg1
        self.arg2 = arg2
        self.arg3 = arg3
        self.arg4 = arg4
class TriangleStmt(AST):
    def __init__(self, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
        self.arg1 = arg1
        self.arg2 = arg2
        self.arg3 = arg3
        self.arg4 = arg4
        self.arg5 = arg5
        self.arg6 = arg6
        self.arg7 = arg7
class FtriangleStmt(AST):
    def __init__(self, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
        self.arg1 = arg1
        self.arg2 = arg2
        self.arg3 = arg3
        self.arg4 = arg4
        self.arg5 = arg5
        self.arg6 = arg6
        self.arg7 = arg7
class TextcolorStmt(AST):
    def __init__(self, arg):
        self.arg = arg
class TextcolorbStmt(AST):
    def __init__(self, arg1, arg2):
        self.arg1 = arg1
        self.arg2 = arg2
class TextsizeStmt(AST):
    def __init__(self, arg):
        self.arg = arg
class ToneStmt(AST):
    def __init__(self, arg1, arg2):
        self.arg1 = arg1
        self.arg2 = arg2
class PinStmt(AST):
    def __init__(self, arg):
        self.arg = arg
class ShowStmt(AST):
    def __init__(self, arg1, arg2, arg3, arg4, arg5, arg6, arg7):
        self.arg1 = arg1
        self.arg2 = arg2
        self.arg3 = arg3
        self.arg4 = arg4
        self.arg5 = arg5
        self.arg6 = arg6
        self.arg7 = arg7
class ImageStmt(AST):
    def __init__(self, arg):
        self.arg = arg

class LoadMapStmt(AST):
    def __init__(self, arg):
        self.arg = arg
class GetCellStmt(AST):
    def __init__(self, arg1, arg2):
        self.arg1 = arg1
        self.arg2 = arg2
class PutCellStmt(AST):
    def __init__(self, arg1, arg2, arg3):
        self.arg1 = arg1
        self.arg2 = arg2
        self.arg3 = arg3

class AndExpr(AST):
    def __init__(self, arg1, arg2):
        self.arg1 = arg1
        self.arg2 = arg2

class OrExpr(AST):
    def __init__(self, arg1, arg2):
        self.arg1 = arg1
        self.arg2 = arg2

class NotExpr(AST):
    def __init__(self, arg):
        self.arg = arg

class BitRExpr(AST):
    def __init__(self, arg1, arg2):
        self.arg1 = arg1
        self.arg2 = arg2

class BitLExpr(AST):
    def __init__(self, arg1, arg2):
        self.arg1 = arg1
        self.arg2 = arg2


# ======================
# 4. Лексер для одной строки (без номера)
# ======================

def tokenize_line(text: str) -> List[Token]:
    tokens = []
    pos = 0
    text = text.strip()
    while pos < len(text):
        if text[pos].isspace():
            pos += 1
            continue
        # Строки
        if text[pos] == '"':
            pos += 1
            start = pos
            while pos < len(text) and text[pos] != '"':
                pos += 1
            if pos >= len(text):
                raise Exception("Незакрытая строка")
            string_val = text[start:pos]
            pos += 1
            tokens.append(Token(STRING, string_val))
            continue
        # Числа
        if text[pos].isdigit():
            start = pos
            while pos < len(text) and (text[pos].isdigit() or text[pos] == '.'):
                pos += 1
            num_str = text[start:pos]
            tokens.append(Token(NUMBER, float(num_str) if '.' in num_str else int(num_str)))
            continue
        # Идентификаторы и ключевые слова
        if text[pos].isalpha() or text[pos] == '_':
            start = pos
            while pos < len(text) and (text[pos].isalnum() or text[pos] == '_'):
                pos += 1
            word = text[start:pos].upper()
            if word == 'LET': tokens.append(Token(LET, word))
            elif word == 'PRINT': tokens.append(Token(PRINT, word))
            elif word == 'IF': tokens.append(Token(IF, word))
            elif word == 'THEN': tokens.append(Token(THEN, word))
            elif word == 'GOTO': tokens.append(Token(GOTO, word))
            elif word == 'GOSUB': tokens.append(Token(GOSUB, word))
            elif word == 'RETURN': tokens.append(Token(RETURN, word))
            elif word == 'INPUT': tokens.append(Token(INPUT, word))
            elif word == 'INKEY': tokens.append(Token(INKEY, word))
            elif word == 'CUR': tokens.append(Token(CUR, word))
            elif word == 'SIN': tokens.append(Token(SIN, word))
            elif word == 'COS': tokens.append(Token(COS, word))
            elif word == 'CLS': tokens.append(Token(CLS, word)) 
            elif word == 'LINE': tokens.append(Token(LINE, word))
            elif word == 'HLINE': tokens.append(Token(HLINE, word))
            elif word == 'VLINE': tokens.append(Token(VLINE, word))
            elif word == 'RECT': tokens.append(Token(RECT, word))
            elif word == 'FRECT': tokens.append(Token(FRECT, word))
            elif word == 'RRECT': tokens.append(Token(RRECT, word))
            elif word == 'CIRCLE': tokens.append(Token(CIRCLE, word))
            elif word == 'FCIRCLE': tokens.append(Token(FCIRCLE, word)) 
            elif word == 'TRIANGLE': tokens.append(Token(TRIANGLE, word))
            elif word == 'FTRIANGLE': tokens.append(Token(FTRIANGLE, word))
            elif word == 'TEXTCOLOR': tokens.append(Token(TEXTCOLOR, word))
            elif word == 'TEXTCOLORB': tokens.append(Token(TEXTCOLORB, word))
            elif word == 'TEXTSIZE': tokens.append(Token(TEXTSIZE, word))
            elif word == 'TONE': tokens.append(Token(TONE, word))
            elif word == 'PIN': tokens.append(Token(PIN, word))
            elif word == 'SHOW': tokens.append(Token(SHOW, word))
            elif word == 'IMAGE': tokens.append(Token(IMAGE, word))
            elif word == 'LOAD_MAP': tokens.append(Token(LOAD_MAP, word))
            elif word == 'GET_CELL': tokens.append(Token(GET_CELL, word))
            elif word == 'PUT_CELL': tokens.append(Token(PUT_CELL, word))
            elif word == 'AND': tokens.append(Token(AND, word))
            elif word == 'OR': tokens.append(Token(OR, word))
            elif word == 'NOT': tokens.append(Token(NOT, word))
            elif word == 'BITR': tokens.append(Token(BITR, word))
            elif word == 'BITL': tokens.append(Token(BITL, word))
            
            else: tokens.append(Token(IDENTIFIER, word))
            continue
        # Операторы
        char = text[pos]

        if char == '=':
            tokens.append(Token(EQUAL, '='))
            pos += 1
        elif char == '+':
            tokens.append(Token(PLUS, '+'))
            pos += 1
        elif char == '-':
            tokens.append(Token(MINUS, '-'))
            pos += 1
        elif char == '*':
            tokens.append(Token(MUL, '*'))
            pos += 1
        elif char == '/':
            print("DEBUG: добавлен токен", Token(DIV, '/'))
            tokens.append(Token(DIV, '/'))
            pos += 1
        elif char == '<':
            if pos + 1 < len(text) and text[pos+1] == '>':
                tokens.append(Token(NOT_EQUAL, '<>'))
                pos += 2
            else:
                tokens.append(Token(LESS, '<'))
                pos += 1
        elif char == '>':
            tokens.append(Token(GREATER, '>'))
            pos += 1
        elif char == '#':
            tokens.append(Token(NOT_EQUAL, '#'))
            pos += 1
        elif char == '(':
            tokens.append(Token(LPAREN, '('))
            pos += 1
        elif char == ')':
            tokens.append(Token(RPAREN, ')'))
            pos += 1
        elif char == ',':
            tokens.append(Token(COMMA, ','))
            pos += 1
        else:
            raise Exception(f"Неизвестный символ: '{char}'")
    tokens.append(Token(EOF, None))
    return tokens

# ======================
# 5. Парсер для одной строки
# ======================

class LineParser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0
        self.current_token = self.tokens[0] if tokens else Token(EOF, None)

    def eat(self, token_type):
        if self.current_token.type == token_type:
            self.pos += 1
            if self.pos < len(self.tokens):
                self.current_token = self.tokens[self.pos]
            else:
                self.current_token = Token(EOF, None)
        else:
            raise Exception(f"Ожидался {token_type}, получен {self.current_token.type}")

    def factor(self):
        token = self.current_token
        if token.type == NUMBER:
            self.eat(NUMBER)
            return Number(token)
        elif token.type == AND:
            self.eat(AND)
            self.eat(LPAREN)
            arg1 = self.expr()
            self.eat(COMMA)
            arg2 = self.expr()
            self.eat(RPAREN)
            return AndExpr(arg1, arg2)
        elif token.type == OR:
            self.eat(OR)
            self.eat(LPAREN)
            arg1 = self.expr()
            self.eat(COMMA)
            arg2 = self.expr()
            self.eat(RPAREN)
            return OrExpr(arg1, arg2)
        elif token.type == NOT:
            self.eat(NOT)
            self.eat(LPAREN)
            arg = self.expr()
            self.eat(RPAREN)
            return NotExpr(arg)
        elif token.type == BITR:
            self.eat(BITR)
            self.eat(LPAREN)
            arg1 = self.expr()
            self.eat(COMMA)
            arg2 = self.expr()
            self.eat(RPAREN)
            return BitRExpr(arg1, arg2)
        elif token.type == BITL:
            self.eat(BITL)
            self.eat(LPAREN)
            arg1 = self.expr()
            self.eat(COMMA)
            arg2 = self.expr()
            self.eat(RPAREN)
            return BitLExpr(arg1, arg2)
        elif token.type == SIN:
            self.eat(SIN)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после SIN")
            self.eat(LPAREN)
            arg = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' после аргумента SIN")
            self.eat(RPAREN)
            return SinExpr(arg)
        elif token.type == COS:
            self.eat(COS)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после COS")
            self.eat(LPAREN)
            arg = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' после аргумента COS")
            self.eat(RPAREN)
            return CosExpr(arg)
        elif token.type == GET_CELL:
            self.eat(GET_CELL)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после GET_CELL")
            self.eat(LPAREN)
            arg1 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в GET_CELL")
            self.eat(COMMA)
            arg2 = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в GET_CELL")
            self.eat(RPAREN)
            return GetCellStmt(arg1, arg2)


        elif token.type == INKEY:
            self.eat(INKEY)
            return InkeyExpr()
        elif token.type == IDENTIFIER:
            self.eat(IDENTIFIER)
            return Variable(token)
        else:
            raise Exception(f"Ожидалось число или переменная, получено {token}")

    def term(self):
        node = self.factor()
        while self.current_token.type in (MUL, DIV):
            op = self.current_token
            self.eat(op.type)
            node = BinOp(node, op, self.factor())
        return node

    def expr(self):
        node = self.term()
        while self.current_token.type in (PLUS, MINUS):
            op = self.current_token
            self.eat(op.type)
            node = BinOp(node, op, self.term())
        return node

    def comparison(self):
        node = self.expr()
        if self.current_token.type in (EQUAL, NOT_EQUAL, LESS, GREATER):
            op = self.current_token
            self.eat(op.type)
            node = BoolOp(node, op, self.expr())
        return node

    def parse(self) -> AST:
        if self.current_token.type == LET:
            self.eat(LET)
            var_token = self.current_token
            self.eat(IDENTIFIER)
            self.eat(EQUAL)
            expr = self.expr()
            return Assignment(Variable(var_token), expr)
        elif self.current_token.type == PRINT:
            self.eat(PRINT)
            if self.current_token.type == STRING:
                token = self.current_token
                self.eat(STRING)
                return PrintStmt(StringLiteral(token))
            else:
                expr = self.expr()
                return PrintStmt(expr)
        elif self.current_token.type == GOTO:
            self.eat(GOTO)
            if self.current_token.type != NUMBER:
                raise Exception("После GOTO должен быть номер строки")
            line_num = int(self.current_token.value)
            self.eat(NUMBER)
            return GotoStmt(line_num)
        elif self.current_token.type == GOSUB:
            self.eat(GOSUB)
            if self.current_token.type != NUMBER:
                raise Exception("После GOSUB должен быть номер строки")
            line_num = int(self.current_token.value)
            self.eat(NUMBER)
            return GosubStmt(line_num)
        elif self.current_token.type == RETURN:
            self.eat(RETURN)
            return ReturnStmt()
        elif self.current_token.type == IF:
            self.eat(IF)
            cond = self.comparison()
            self.eat(THEN)
            then_stmt = self.parse()
            return IfStmt(cond, then_stmt)
        elif self.current_token.type == INPUT:
            self.eat(INPUT)
            var_token = self.current_token
            self.eat(IDENTIFIER)
            return InputStmt(Variable(var_token))
        elif self.current_token.type == CUR:
            self.eat(CUR)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после CUR")
            self.eat(LPAREN)
            arg1 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в CUR")
            self.eat(COMMA)
            arg2 = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в CUR")
            self.eat(RPAREN)
            return CurStmt(arg1, arg2)
        elif self.current_token.type == CLS:
            self.eat(CLS)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после CLS")
            self.eat(LPAREN)
            arg = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в CLS")
            self.eat(RPAREN)
            return ClsStmt(arg)
        elif self.current_token.type == LINE:
            self.eat(LINE)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после LINE")
            self.eat(LPAREN)
            arg1 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в LINE")
            self.eat(COMMA)
            arg2 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в LINE")
            self.eat(COMMA)
            arg3 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в LINE")
            self.eat(COMMA)
            arg4 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в LINE")
            self.eat(COMMA)
            arg5 = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в LINE")
            self.eat(RPAREN)
            return LineStmt(arg1, arg2, arg3, arg4, arg5)
        elif self.current_token.type == HLINE:
            self.eat(HLINE)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после HLINE")
            self.eat(LPAREN)
            arg1 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в HLINE")
            self.eat(COMMA)
            arg2 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в HLINE")
            self.eat(COMMA)
            arg3 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в HLINE")
            self.eat(COMMA)
            arg4 = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в HLINE")
            self.eat(RPAREN)
            return HlineStmt(arg1, arg2, arg3, arg4) 
        elif self.current_token.type == VLINE:
            self.eat(VLINE)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после VLINE")
            self.eat(LPAREN)
            arg1 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в VLINE")
            self.eat(COMMA)
            arg2 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в VLINE")
            self.eat(COMMA)
            arg3 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в VLINE")
            self.eat(COMMA)
            arg4 = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в VLINE")
            self.eat(RPAREN)
            return VlineStmt(arg1, arg2, arg3, arg4)
        elif self.current_token.type == RECT:
            self.eat(RECT)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после RECT")
            self.eat(LPAREN)
            arg1 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в RECT")
            self.eat(COMMA)
            arg2 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в RECT")
            self.eat(COMMA)
            arg3 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в RECT")
            self.eat(COMMA)
            arg4 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в RECT")
            self.eat(COMMA)
            arg5 = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в RECT")
            self.eat(RPAREN)
            return RectStmt(arg1, arg2, arg3, arg4, arg5)
        elif self.current_token.type == FRECT:
            self.eat(FRECT)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после FRECT")
            self.eat(LPAREN)
            arg1 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в FRECT")
            self.eat(COMMA)
            arg2 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в FRECT")
            self.eat(COMMA)
            arg3 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в FRECT")
            self.eat(COMMA)
            arg4 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в FRECT")
            self.eat(COMMA)
            arg5 = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в FRECT")
            self.eat(RPAREN)
            return FrectStmt(arg1, arg2, arg3, arg4, arg5)
        elif self.current_token.type == RRECT:
            self.eat(RRECT)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после RRECT")
            self.eat(LPAREN)
            arg1 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в RRECT")
            self.eat(COMMA)
            arg2 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в RRECT")
            self.eat(COMMA)
            arg3 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в RRECT")
            self.eat(COMMA)
            arg4 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в RRECT")
            self.eat(COMMA)
            arg5 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в RRECT")
            self.eat(COMMA)
            arg6 = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в RRECT")
            self.eat(RPAREN)
            return RrectStmt(arg1, arg2, arg3, arg4, arg5, arg6)
        elif self.current_token.type == CIRCLE:
            self.eat(CIRCLE)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после CIRCLE")
            self.eat(LPAREN)
            arg1 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в CIRCLE")
            self.eat(COMMA)
            arg2 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в CIRCLE")
            self.eat(COMMA)
            arg3 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в CIRCLE")
            self.eat(COMMA)
            arg4 = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в CIRCLE")
            self.eat(RPAREN)
            return CircleStmt(arg1, arg2, arg3, arg4)
        elif self.current_token.type == FCIRCLE:
            self.eat(FCIRCLE)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после FCIRCLE")
            self.eat(LPAREN)
            arg1 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в FCIRCLE")
            self.eat(COMMA)
            arg2 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в FCIRCLE")
            self.eat(COMMA)
            arg3 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в FCIRCLE")
            self.eat(COMMA)
            arg4 = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в FCIRCLE")
            self.eat(RPAREN)
            return FcircleStmt(arg1, arg2, arg3, arg4)
        elif self.current_token.type == TRIANGLE:
            self.eat(TRIANGLE)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после TRIANGLE")
            self.eat(LPAREN)
            arg1 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в TRIANGLE")
            self.eat(COMMA)
            arg2 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в TRIANGLE")
            self.eat(COMMA)
            arg3 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в TRIANGLE")
            self.eat(COMMA)
            arg4 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в TRIANGLE")
            self.eat(COMMA)
            arg5 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в TRIANGLE")
            self.eat(COMMA)
            arg6 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в TRIANGLE")
            self.eat(COMMA)
            arg7 = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в TRIANGLE")
            self.eat(RPAREN)
            return TriangleStmt(arg1, arg2, arg3, arg4, arg5, arg6, arg7)
        elif self.current_token.type == FTRIANGLE:
            self.eat(FTRIANGLE)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после FTRIANGLE")
            self.eat(LPAREN)
            arg1 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в FTRIANGLE")
            self.eat(COMMA)
            arg2 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в FTRIANGLE")
            self.eat(COMMA)
            arg3 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в FTRIANGLE")
            self.eat(COMMA)
            arg4 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в FTRIANGLE")
            self.eat(COMMA)
            arg5 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в FTRIANGLE")
            self.eat(COMMA)
            arg6 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в FTRIANGLE")
            self.eat(COMMA)
            arg7 = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в FTRIANGLE")
            self.eat(RPAREN)
            return FtriangleStmt(arg1, arg2, arg3, arg4, arg5, arg6, arg7)

        elif self.current_token.type == TEXTCOLOR:
            self.eat(TEXTCOLOR)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после TEXTCOLOR")
            self.eat(LPAREN)
            arg = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в TEXTCOLOR")
            self.eat(RPAREN)
            return TextcolorStmt(arg)
        elif self.current_token.type == TEXTCOLORB:
            self.eat(TEXTCOLORB)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после TEXTCOLORB")
            self.eat(LPAREN)
            arg1 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в TEXTCOLORB")
            self.eat(COMMA)
            arg2 = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в TEXTCOLORB")
            self.eat(RPAREN)
            return TextcolorbStmt(arg1, arg2)
        elif self.current_token.type == TEXTSIZE:
            self.eat(TEXTSIZE)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после TEXTSIZE")
            self.eat(LPAREN)
            arg = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в TEXTSIZE")
            self.eat(RPAREN)
            return TextsizeStmt(arg)
        elif self.current_token.type == TONE:
            self.eat(TONE)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после TONE")
            self.eat(LPAREN)
            arg1 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в TONE")
            self.eat(COMMA)
            arg2 = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в TONE")
            self.eat(RPAREN)
            return ToneStmt(arg1, arg2)
        elif self.current_token.type == PIN:
            self.eat(PIN)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после PIN")
            self.eat(LPAREN)
            arg = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в PIN")
            self.eat(RPAREN)
            return PinStmt(arg)
        elif self.current_token.type == SHOW:
            self.eat(SHOW)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после SHOW")
            self.eat(LPAREN)
            arg1 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в SHOW")
            self.eat(COMMA)
            arg2 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в SHOW")
            self.eat(COMMA)
            arg3 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в SHOW")
            self.eat(COMMA)
            arg4 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в SHOW")
            self.eat(COMMA)
            arg5 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в SHOW")
            self.eat(COMMA)
            arg6 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в SHOW")
            self.eat(COMMA)
            arg7 = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в SHOW")
            self.eat(RPAREN)
            return ShowStmt(arg1, arg2, arg3, arg4, arg5, arg6, arg7)
        elif self.current_token.type == IMAGE:
            self.eat(IMAGE)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после IMAGE")
            self.eat(LPAREN)
            arg = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в IMAGE")
            self.eat(RPAREN)
            return ImageStmt(arg)
        elif self.current_token.type == LOAD_MAP:
            self.eat(LOAD_MAP)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после LOAD_MAP")
            self.eat(LPAREN)
            arg = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в LOAD_MAP")
            self.eat(RPAREN)
            return LoadMapStmt(arg)
        elif self.current_token.type == PUT_CELL:
            self.eat(PUT_CELL)
            if self.current_token.type != LPAREN:
                raise Exception("Ожидалась '(' после PUT_CELL")
            self.eat(LPAREN)
            arg1 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в PUT_CELL")
            self.eat(COMMA)
            arg2 = self.expr()
            if self.current_token.type != COMMA:
                raise Exception("Ожидалась ',' в PUT_CELL")
            self.eat(COMMA)
            arg3 = self.expr()
            if self.current_token.type != RPAREN:
                raise Exception("Ожидалась ')' в PUT_CELL")
            self.eat(RPAREN)
            return PutCellStmt(arg1, arg2, arg3)
        else:
            raise Exception(f"Неизвестная команда: {self.current_token}")

# ======================
# 6. Компилятор в байт-код
# ======================

class BytecodeCompiler:
    def __init__(self):
        self.bytecode: List[Tuple[int, Any]] = []
        self.line_to_index: Dict[int, int] = {}  # номер строки → индекс в байт-коде
        self.unresolved_jumps: List[Tuple[int, int]] = []  # (позиция в байт-коде, номер строки)

    def collect_variables(self, node, var_set):
        if isinstance(node, Variable):
            var_set.add(node.name)
        elif isinstance(node, Assignment):
            var_set.add(node.var.name)
            self.collect_variables(node.expr, var_set)
        elif isinstance(node, BinOp):
            self.collect_variables(node.left, var_set)
            self.collect_variables(node.right, var_set)
        elif isinstance(node, BoolOp):
            self.collect_variables(node.left, var_set)
            self.collect_variables(node.right, var_set)
        elif isinstance(node, IfStmt):
            self.collect_variables(node.condition, var_set)
            self.collect_variables(node.then_stmt, var_set)
        elif hasattr(node, 'expr'):
            self.collect_variables(node.expr, var_set)
        elif hasattr(node, 'arg'):
            self.collect_variables(node.arg, var_set)
        elif hasattr(node, 'arg1'):
            self.collect_variables(node.arg1, var_set)
            self.collect_variables(node.arg2, var_set)

    def emit(self, opcode, operand=None):
        self.bytecode.append((opcode, operand))

    def visit(self, node):
        method = 'visit_' + type(node).__name__
        return getattr(self, method, self.generic_visit)(node)

    def generic_visit(self, node):
        raise Exception(f'Нет метода visit_{type(node).__name__}')

    def visit_Assignment(self, node):
        self.visit(node.expr)
        idx = self.var_to_index[node.var.name]
        self.emit(STORE_VAR, idx)

    def visit_PrintStmt(self, node):
        if isinstance(node.expr, StringLiteral):
            self.emit(PRINT_STRING, node.expr.value)
        else:
            self.visit(node.expr)
            self.emit(PRINT_NUM)

    def visit_GotoStmt(self, node):
        pos = len(self.bytecode)
        self.emit(JUMP, None)  # заглушка
        self.unresolved_jumps.append((pos, node.line_number))

    def visit_GosubStmt(self, node):
        pos = len(self.bytecode)
        self.emit(CALL, None)  # заглушка
        self.unresolved_jumps.append((pos, node.line_number))

    def visit_ReturnStmt(self, node):
        self.emit(RET)

    def visit_IfStmt(self, node):
        self.visit(node.condition)
        jump_false_pos = len(self.bytecode)
        self.emit(JUMP_IF_FALSE, None)  # заглушка
        self.visit(node.then_stmt)
        # Запоминаем позицию для разрешения
        self.bytecode[jump_false_pos] = (JUMP_IF_FALSE, len(self.bytecode))

    def visit_Number(self, node):
        self.emit(LOAD_CONST, float(node.value))

    def visit_Variable(self, node):
        idx = self.var_to_index[node.name]
        self.emit(LOAD_VAR, idx)

    def visit_BinOp(self, node):
        self.visit(node.left)
        self.visit(node.right)
        op_map = {PLUS: OP_ADD, MINUS: OP_SUB, MUL: OP_MUL, DIV: OP_DIV}
        self.emit(op_map[node.op.type])

    def visit_BoolOp(self, node):
        self.visit(node.left)
        self.visit(node.right)
        op_map = {
            EQUAL: EQUAL_OP,
            NOT_EQUAL: NOT_EQUAL_OP,
            LESS: LESS_OP,
            GREATER: GREATER_OP
        }
        self.emit(op_map[node.op.type])

    def visit_InputStmt(self, node):
        var_index = self.var_to_index[node.var.name]
        self.emit(INPUT_OPCODE, var_index)  # ← индекс (число)

    def visit_InkeyExpr(self, node):
        self.emit(INKEY_OPCODE)
    
    def visit_CurStmt(self, node):
        # Сначала вычисляем аргументы (они кладутся на стек)
        self.visit(node.arg1)
        self.visit(node.arg2)
        # Затем вызываем CUR — он заберёт 2 значения со стека
        self.emit(CUR_OPCODE)

    def visit_ClsStmt(self, node):
        self.visit(node.arg)
        self.emit(CLS_OP)
        
    def visit_LineStmt(self, node):
        # Сначала вычисляем аргументы (они кладутся на стек)
        self.visit(node.arg1)
        self.visit(node.arg2)
        self.visit(node.arg3)
        self.visit(node.arg4)
        self.visit(node.arg5)
        self.emit(LINE_OP)
        
    def visit_HlineStmt(self, node):
        # Сначала вычисляем аргументы (они кладутся на стек)
        self.visit(node.arg1)
        self.visit(node.arg2)
        self.visit(node.arg3)
        self.visit(node.arg4)
        self.emit(HLINE_OP)
        
    def visit_VlineStmt(self, node):
        # Сначала вычисляем аргументы (они кладутся на стек)
        self.visit(node.arg1)
        self.visit(node.arg2)
        self.visit(node.arg3)
        self.visit(node.arg4)
        self.emit(VLINE_OP)
        
    def visit_RectStmt(self, node):
        # Сначала вычисляем аргументы (они кладутся на стек)
        self.visit(node.arg1)
        self.visit(node.arg2)
        self.visit(node.arg3)
        self.visit(node.arg4)
        self.visit(node.arg5)
        self.emit(RECT_OP)
        
    def visit_FrectStmt(self, node):
        # Сначала вычисляем аргументы (они кладутся на стек)
        self.visit(node.arg1)
        self.visit(node.arg2)
        self.visit(node.arg3)
        self.visit(node.arg4)
        self.visit(node.arg5)
        self.emit(FRECT_OP)
        
    def visit_RrectStmt(self, node):
        # Сначала вычисляем аргументы (они кладутся на стек)
        self.visit(node.arg1)
        self.visit(node.arg2)
        self.visit(node.arg3)
        self.visit(node.arg4)
        self.visit(node.arg5)
        self.visit(node.arg6)
        self.emit(RRECT_OP)
        
    def visit_CircleStmt(self, node):
        # Сначала вычисляем аргументы (они кладутся на стек)
        self.visit(node.arg1)
        self.visit(node.arg2)
        self.visit(node.arg3)
        self.visit(node.arg4)
        self.emit(CIRCLE_OP)
        
    def visit_FcircleStmt(self, node):
        # Сначала вычисляем аргументы (они кладутся на стек)
        self.visit(node.arg1)
        self.visit(node.arg2)
        self.visit(node.arg3)
        self.visit(node.arg4)
        self.emit(FCIRCLE_OP)
        
    def visit_TriangleStmt(self, node):
        # Сначала вычисляем аргументы (они кладутся на стек)
        self.visit(node.arg1)
        self.visit(node.arg2)
        self.visit(node.arg3)
        self.visit(node.arg4)
        self.visit(node.arg5)
        self.visit(node.arg6)
        self.visit(node.arg7)
        self.emit(TRIANGLE_OP)
        
    def visit_FtriangleStmt(self, node):
        # Сначала вычисляем аргументы (они кладутся на стек)
        self.visit(node.arg1)
        self.visit(node.arg2)
        self.visit(node.arg3)
        self.visit(node.arg4)
        self.visit(node.arg5)
        self.visit(node.arg6)
        self.visit(node.arg7)
        self.emit(FTRIANGLE_OP)
        
    def visit_TextcolorStmt(self, node):
        # Сначала вычисляем аргументы (они кладутся на стек)
        self.visit(node.arg)
        self.emit(TEXTCOLOR_OP)
        
    def visit_TextcolorbStmt(self, node):
        # Сначала вычисляем аргументы (они кладутся на стек)
        self.visit(node.arg1)
        self.visit(node.arg2)
        self.emit(TEXTCOLORB_OP)
        
    def visit_TextsizeStmt(self, node):
        # Сначала вычисляем аргументы (они кладутся на стек)
        self.visit(node.arg)
        self.emit(TEXTSIZE_OP)
        
    def visit_ToneStmt(self, node):
        # Сначала вычисляем аргументы (они кладутся на стек)
        self.visit(node.arg1)
        self.visit(node.arg2)
        self.emit(TONE_OP)
        
    def visit_PinStmt(self, node):
        # Сначала вычисляем аргументы (они кладутся на стек)
        self.visit(node.arg)
        self.emit(PIN_OP)

    def visit_ShowStmt(self, node):
        # Сначала вычисляем аргументы (они кладутся на стек)
        self.visit(node.arg1)
        self.visit(node.arg2)
        self.visit(node.arg3)
        self.visit(node.arg4)
        self.visit(node.arg5)
        self.visit(node.arg6)
        self.visit(node.arg7)
        self.emit(SHOW_OP)
    def visit_ImageStmt(self, node):
        # Сначала вычисляем аргументы (они кладутся на стек)
        self.visit(node.arg)
        self.emit(IMAGE_OP)
    def visit_LoadMapStmt(self, node):
        # Сначала вычисляем аргументы (они кладутся на стек)
        self.visit(node.arg)
        self.emit(LOAD_MAP_OP)
    def visit_GetCellStmt(self, node):
        # Сначала вычисляем аргументы (они кладутся на стек)
        self.visit(node.arg1)
        self.visit(node.arg2)
        self.emit(GET_CELL_OP)
    def visit_PutCellStmt(self, node):
        # Сначала вычисляем аргументы (они кладутся на стек)
        self.visit(node.arg1)
        self.visit(node.arg2)
        self.visit(node.arg3)
        self.emit(PUT_CELL_OP)

    def visit_SinExpr(self, node):
        self.visit(node.arg)      # вычисляем аргумент → кладём на стек
        self.emit(SIN_OPCODE)     # применяем SIN

    def visit_CosExpr(self, node):
        self.visit(node.arg)      # вычисляем аргумент → кладём на стек
        self.emit(COS_OPCODE)     # применяем COS

    def visit_AndExpr(self, node):
        self.visit(node.arg1)
        self.visit(node.arg2)
        self.emit(AND_OP)

    def visit_OrExpr(self, node):
        self.visit(node.arg1)
        self.visit(node.arg2)
        self.emit(OR_OP)

    def visit_NotExpr(self, node):
        self.visit(node.arg)
        self.emit(NOT_OP)

    def visit_BitRExpr(self, node):
        self.visit(node.arg1)
        self.visit(node.arg2)
        self.emit(BITR_OP)

    def visit_BitLExpr(self, node):
        self.visit(node.arg1)
        self.visit(node.arg2)
        self.emit(BITL_OP)

    def compile(self, program_lines: Dict[int, AST]) -> List[Tuple[int, Any]]:
        # Собираем все переменные из всех строк
        var_set = set()
        sorted_lines = sorted(program_lines.items())
        for _, ast in sorted_lines:
            self.collect_variables(ast, var_set)
        
        # Строим таблицу: имя → индекс
        self.var_to_index = {name: idx for idx, name in enumerate(sorted(var_set))}
        print("Таблица переменных:", self.var_to_index)

        # Генерация байт-кода
        self.bytecode = []
        self.line_to_index = {}
        self.unresolved_jumps = []

        for line_num, ast in sorted_lines:
            self.line_to_index[line_num] = len(self.bytecode)
            self.visit(ast)

        # Разрешение прыжков
        for pos, target_line in self.unresolved_jumps:
            if target_line not in self.line_to_index:
                raise Exception(f"Нет строки {target_line}")
            self.bytecode[pos] = (self.bytecode[pos][0], self.line_to_index[target_line])

        return self.bytecode

# ======================
# 7. Стековая виртуальная машина
# ======================

class StackVM:

    # В начале класса StackVM (после class StackVM:)
    FONT_5x7 = [
        # Каждый символ — 7 байт (по одному на строку), 5 битов используются
        # Пример для символа ' ' (пробел) — 32-й в ASCII
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,  # 32: ' '
        0x00, 0x00, 0x2F, 0x00, 0x00, 0x00, 0x00,  # 33: '!'
        0x00, 0x03, 0x00, 0x03, 0x00, 0x00, 0x00,  # 34: '"'
        0x14, 0x7F, 0x14, 0x7F, 0x14, 0x00, 0x00,  # 35: '#'
        0x24, 0x2A, 0x7F, 0x2A, 0x12, 0x00, 0x00,  # 36: '$'
        0x23, 0x13, 0x08, 0x64, 0x62, 0x00, 0x00,  # 37: '%'
        0x36, 0x49, 0x55, 0x22, 0x50, 0x00, 0x00,  # 38: '&'
        0x00, 0x05, 0x03, 0x00, 0x00, 0x00, 0x00,  # 39: "'"
        0x00, 0x1C, 0x22, 0x41, 0x00, 0x00, 0x00,  # 40: '('
        0x00, 0x41, 0x22, 0x1C, 0x00, 0x00, 0x00,  # 41: ')'
        0x14, 0x08, 0x3E, 0x08, 0x14, 0x00, 0x00,  # 42: '*'
        0x08, 0x08, 0x3E, 0x08, 0x08, 0x00, 0x00,  # 43: '+'
        0x00, 0x50, 0x30, 0x00, 0x00, 0x00, 0x00,  # 44: ','
        0x08, 0x08, 0x08, 0x08, 0x08, 0x00, 0x00,  # 45: '-'
        0x00, 0x60, 0x60, 0x00, 0x00, 0x00, 0x00,  # 46: '.'
        0x20, 0x10, 0x08, 0x04, 0x02, 0x00, 0x00,  # 47: '/'
        0x3E, 0x51, 0x49, 0x45, 0x3E, 0x00, 0x00,  # 48: '0'
        0x00, 0x42, 0x7F, 0x40, 0x00, 0x00, 0x00,  # 49: '1'
        0x42, 0x61, 0x51, 0x49, 0x46, 0x00, 0x00,  # 50: '2'
        0x21, 0x41, 0x45, 0x4B, 0x31, 0x00, 0x00,  # 51: '3'
        0x18, 0x14, 0x12, 0x7F, 0x10, 0x00, 0x00,  # 52: '4'
        0x27, 0x45, 0x45, 0x45, 0x39, 0x00, 0x00,  # 53: '5'
        0x3C, 0x4A, 0x49, 0x49, 0x30, 0x00, 0x00,  # 54: '6'
        0x01, 0x71, 0x09, 0x05, 0x03, 0x00, 0x00,  # 55: '7'
        0x36, 0x49, 0x49, 0x49, 0x36, 0x00, 0x00,  # 56: '8'
        0x06, 0x49, 0x49, 0x29, 0x1E, 0x00, 0x00,  # 57: '9'
        0x00, 0x36, 0x36, 0x00, 0x00, 0x00, 0x00,  # 58: ':'
        0x00, 0x56, 0x36, 0x00, 0x00, 0x00, 0x00,  # 59: ';'
        0x08, 0x14, 0x22, 0x41, 0x00, 0x00, 0x00,  # 60: '<'
        0x14, 0x14, 0x14, 0x14, 0x14, 0x00, 0x00,  # 61: '='
        0x41, 0x22, 0x14, 0x08, 0x00, 0x00, 0x00,  # 62: '>'
        0x02, 0x01, 0x51, 0x09, 0x06, 0x00, 0x00,  # 63: '?'
        0x32, 0x49, 0x59, 0x51, 0x3E, 0x00, 0x00,  # 64: '@'
        0x7C, 0x12, 0x11, 0x12, 0x7C, 0x00, 0x00,  # 65: 'A'
        0x7F, 0x49, 0x49, 0x49, 0x36, 0x00, 0x00,  # 66: 'B'
        0x3C, 0x4A, 0x49, 0x49, 0x26, 0x00, 0x00,  # 67: 'C'
        0x7F, 0x41, 0x41, 0x22, 0x1C, 0x00, 0x00,  # 68: 'D'
        0x7F, 0x49, 0x49, 0x49, 0x41, 0x00, 0x00,  # 69: 'E'
        0x7F, 0x09, 0x09, 0x09, 0x01, 0x00, 0x00,  # 70: 'F'
        0x3C, 0x4A, 0x49, 0x49, 0x32, 0x00, 0x00,  # 71: 'G'
        0x7F, 0x08, 0x08, 0x08, 0x7F, 0x00, 0x00,  # 72: 'H'
        0x00, 0x41, 0x7F, 0x41, 0x00, 0x00, 0x00,  # 73: 'I'
        0x20, 0x40, 0x41, 0x3F, 0x01, 0x00, 0x00,  # 74: 'J'
        0x7F, 0x08, 0x14, 0x22, 0x41, 0x00, 0x00,  # 75: 'K'
        0x7F, 0x40, 0x40, 0x40, 0x40, 0x00, 0x00,  # 76: 'L'
        0x7F, 0x02, 0x0C, 0x02, 0x7F, 0x00, 0x00,  # 77: 'M'
        0x7F, 0x04, 0x08, 0x10, 0x7F, 0x00, 0x00,  # 78: 'N'
        0x3E, 0x41, 0x41, 0x41, 0x3E, 0x00, 0x00,  # 79: 'O'
        0x7F, 0x09, 0x09, 0x09, 0x06, 0x00, 0x00,  # 80: 'P'
        0x3E, 0x41, 0x51, 0x21, 0x5E, 0x00, 0x00,  # 81: 'Q'
        0x7F, 0x09, 0x19, 0x29, 0x46, 0x00, 0x00,  # 82: 'R'
        0x46, 0x49, 0x49, 0x49, 0x31, 0x00, 0x00,  # 83: 'S'
        0x01, 0x01, 0x7F, 0x01, 0x01, 0x00, 0x00,  # 84: 'T'
        0x3F, 0x40, 0x40, 0x40, 0x3F, 0x00, 0x00,  # 85: 'U'
        0x1F, 0x20, 0x40, 0x20, 0x1F, 0x00, 0x00,  # 86: 'V'
        0x3F, 0x40, 0x38, 0x40, 0x3F, 0x00, 0x00,  # 87: 'W'
        0x63, 0x14, 0x08, 0x14, 0x63, 0x00, 0x00,  # 88: 'X'
        0x07, 0x08, 0x70, 0x08, 0x07, 0x00, 0x00,  # 89: 'Y'
        0x61, 0x51, 0x49, 0x45, 0x43, 0x00, 0x00,  # 90: 'Z'
        0x00, 0x7F, 0x41, 0x41, 0x00, 0x00, 0x00,  # 91: '['
        0x02, 0x04, 0x08, 0x10, 0x20, 0x00, 0x00,  # 92: '\'
        0x00, 0x41, 0x41, 0x7F, 0x00, 0x00, 0x00,  # 93: ']'
        0x04, 0x02, 0x01, 0x02, 0x04, 0x00, 0x00,  # 94: '^'
        0x40, 0x40, 0x40, 0x40, 0x40, 0x00, 0x00,  # 95: '_'
        0x00, 0x01, 0x02, 0x04, 0x00, 0x00, 0x00,  # 96: '`'
        0x20, 0x54, 0x54, 0x54, 0x78, 0x00, 0x00,  # 97: 'a'
        0x7F, 0x48, 0x44, 0x44, 0x38, 0x00, 0x00,  # 98: 'b'
        0x38, 0x44, 0x44, 0x44, 0x20, 0x00, 0x00,  # 99: 'c'
        0x38, 0x44, 0x44, 0x48, 0x7F, 0x00, 0x00,  # 100: 'd'
        0x38, 0x54, 0x54, 0x54, 0x18, 0x00, 0x00,  # 101: 'e'
        0x08, 0x7E, 0x09, 0x01, 0x02, 0x00, 0x00,  # 102: 'f'
        0x18, 0xA4, 0xA4, 0xA4, 0x7C, 0x00, 0x00,  # 103: 'g'
        0x7F, 0x08, 0x04, 0x04, 0x78, 0x00, 0x00,  # 104: 'h'
        0x00, 0x44, 0x7D, 0x40, 0x00, 0x00, 0x00,  # 105: 'i'
        0x20, 0x40, 0x44, 0x3D, 0x00, 0x00, 0x00,  # 106: 'j'
        0x7F, 0x10, 0x28, 0x44, 0x00, 0x00, 0x00,  # 107: 'k'
        0x00, 0x41, 0x7F, 0x40, 0x00, 0x00, 0x00,  # 108: 'l'
        0x7C, 0x04, 0x78, 0x04, 0x78, 0x00, 0x00,  # 109: 'm'
        0x7C, 0x08, 0x04, 0x04, 0x78, 0x00, 0x00,  # 110: 'n'
        0x38, 0x44, 0x44, 0x44, 0x38, 0x00, 0x00,  # 111: 'o'
        0xF8, 0x24, 0x24, 0x24, 0x18, 0x00, 0x00,  # 112: 'p'
        0x18, 0x24, 0x24, 0x24, 0xF8, 0x00, 0x00,  # 113: 'q'
        0x7C, 0x08, 0x04, 0x04, 0x08, 0x00, 0x00,  # 114: 'r'
        0x48, 0x54, 0x54, 0x54, 0x20, 0x00, 0x00,  # 115: 's'
        0x04, 0x3F, 0x44, 0x40, 0x20, 0x00, 0x00,  # 116: 't'
        0x3C, 0x40, 0x40, 0x20, 0x7C, 0x00, 0x00,  # 117: 'u'
        0x1C, 0x20, 0x40, 0x20, 0x1C, 0x00, 0x00,  # 118: 'v'
        0x3C, 0x40, 0x30, 0x40, 0x3C, 0x00, 0x00,  # 119: 'w'
        0x44, 0x28, 0x10, 0x28, 0x44, 0x00, 0x00,  # 120: 'x'
        0x1C, 0xA0, 0xA0, 0xA0, 0x7C, 0x00, 0x00,  # 121: 'y'
        0x44, 0x64, 0x54, 0x4C, 0x44, 0x00, 0x00,  # 122: 'z'
        0x08, 0x36, 0x41, 0x41, 0x3E, 0x00, 0x00,  # 123: '{'
        0x00, 0x7F, 0x00, 0x00, 0x00, 0x00, 0x00,  # 124: '|'
        0x3E, 0x41, 0x41, 0x36, 0x08, 0x00, 0x00,  # 125: '}'
        0x08, 0x08, 0x2A, 0x1C, 0x08, 0x00, 0x00,  # 126: '~'
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,  # 127: DEL (пробел)
    ]

    def __init__(self, num_vars: int, display=None, input_callback=None, key_getter=None, yield_callback=None):
        self.stack = []
        self.vars = [0.0] * num_vars  # массив переменных
        self.call_stack = []
        self.display = display
        self.input_callback = input_callback  # для INPUT
        self.key_getter = key_getter
        # Цвета текста (по умолчанию — белый на чёрном)
        self.text_color = "#FFFFFF"      # белый
        self.text_bg_color = "#000000"   # чёрный
        # Позиция курсора (в пикселях)
        self.cursor_x = 0
        self.cursor_y = 0
        # Размер шрифта (ширина, высота) в пикселях
        self.font_width = 5   # по умолчанию
        self.font_height = 7  # по умолчанию
        self.yield_callback = yield_callback
        self.yield_counter = 0
        self.sprites = []
        self.screens = []
        self.current_map = None  # текущая загруженная карта (220 байт)

    def _value_to_color(self, value):
        """
        Преобразует значение в цвет.
        Поддержка:
          - строка: "#FF0000", "red"
          - число: 0xRRGGBB или 0-15 (палитра)
        """
        if isinstance(value, str):
            return value
        elif isinstance(value, (int, float)):
            val = int(value)
            if 0 <= val <= 15:
                # Простая палитра 16 цветов (как в CGA)
                palette = [
                    "#000000", "#0000AA", "#00AA00", "#00AAAA",
                    "#AA0000", "#AA00AA", "#AA5500", "#AAAAAA",
                    "#555555", "#5555FF", "#55FF55", "#55FFFF",
                    "#FF5555", "#FF55FF", "#FFFF55", "#FFFFFF"
                ]
                return palette[val]
            else:
                # Предполагаем 0xRRGGBB
                r = (val >> 16) & 0xFF
                g = (val >> 8) & 0xFF
                b = val & 0xFF
                return f"#{r:02X}{g:02X}{b:02X}"
        else:
            return "#FFFFFF"  # белый по умолчанию
    
    def _print_text(self, text):
        """
        Выводит текст на графический дисплей с учётом размера шрифта.
        """
        if not self.display:
            self.display.display_output(f"{text}\n")
            return

        x, y = self.cursor_x, self.cursor_y
        color = self.text_color

        print(f"PRINT {text}")

        # Ширина одного символа (с пробелом)
        char_width = self.font_width + 1

        for char in text:
            if char == '\n':
                x = 0
                y += self.font_height
                if y >= 90:
                    y = 0
                continue

            # Рисуем символ
            self._draw_char(x, y, char, color)
            x += char_width

            # Перенос строки
            if x >= 160:
                x = 0
                y += self.font_height
                if y >= 90:
                    y = 0

        self.cursor_x = x
        self.cursor_y = y

    def _draw_char(self, x, y, char, color):
        """
        Рисует один символ в позиции (x, y) с учётом текущего размера шрифта.
        """
        if not self.display:
            return

        char_code = ord(char)
        if char_code < 32 or char_code > 127:
            char_code = 32

        font_index = (char_code - 32) * 7

        # Масштаб: сколько пикселей на один логический пиксель шрифта
        scale_x = max(1, self.font_width // 5)
        scale_y = max(1, self.font_height // 7)

        for row in range(5):
            if font_index + row >= len(self.FONT_5x7):
                continue
            byte = self.FONT_5x7[font_index + row]
            for col in range(7):
                if byte & (1 << col):  # младший бит = левый край
                    # Растягиваем пиксель до блока scale_x × scale_y
                    for dy in range(scale_y):
                        for dx in range(scale_x):
                            # px = x + col * scale_x + dx
                            # py = y + row * scale_y + dy
                            px = x + row * scale_x + dx
                            py = y + col * scale_y + dy
                            if 0 <= px < 160 and 0 <= py < 90:
                                self.display.plot_pixel(px, py, color)

    def run(self, bytecode: List[Tuple[int, Any]]):
        ip = 0
        while ip < len(bytecode):
            # Уступка управления каждые 100 инструкций
            self.yield_counter += 1
            if self.yield_counter >= 100:
                if self.yield_callback:
                    self.yield_callback()
                self.yield_counter = 0

            opcode, operand = bytecode[ip]
            ip += 1

            if opcode == LOAD_CONST:
                self.stack.append(operand)
            elif opcode == LOAD_VAR:
                idx = int(operand)
                self.stack.append(self.vars[idx])
            elif opcode == STORE_VAR:
                idx = int(operand)
                self.vars[idx] = self.stack.pop()
            elif opcode == OP_ADD:
                b, a = self.stack.pop(), self.stack.pop()
                self.stack.append(a + b)
            elif opcode == OP_SUB:
                b, a = self.stack.pop(), self.stack.pop()
                self.stack.append(a - b)
            elif opcode == OP_MUL:
                b, a = self.stack.pop(), self.stack.pop()
                self.stack.append(a * b)
            elif opcode == OP_DIV:
                b, a = self.stack.pop(), self.stack.pop()
                if b == 0:
                    raise ZeroDivisionError("Деление на ноль")
                self.stack.append(a / b)
            elif opcode == EQUAL_OP:
                b, a = self.stack.pop(), self.stack.pop()
                self.stack.append(1.0 if a == b else 0.0)
            elif opcode == NOT_EQUAL_OP:
                b, a = self.stack.pop(), self.stack.pop()
                self.stack.append(1.0 if a != b else 0.0)
            elif opcode == LESS_OP:
                b, a = self.stack.pop(), self.stack.pop()
                self.stack.append(1.0 if a < b else 0.0)
            elif opcode == GREATER_OP:
                b, a = self.stack.pop(), self.stack.pop()
                self.stack.append(1.0 if a > b else 0.0)
            elif opcode == PRINT_NUM:
                if self.display:
                    self._print_text(f"{self.stack.pop()}")
            elif opcode == PRINT_STRING:
                if self.display:
                    self._print_text(operand)
                else:
                    print(operand)
            elif opcode == JUMP_IF_FALSE:
                cond = self.stack.pop()
                if cond == 0.0:
                    ip = operand
            elif opcode == JUMP:
                ip = operand
            elif opcode == CALL:
                self.call_stack.append(ip)
                ip = operand
            elif opcode == RET:
                if not self.call_stack:
                    raise Exception("RETURN вне подпрограммы")
                ip = self.call_stack.pop()
            elif opcode == INPUT_OPCODE:
                var_index = operand
                print(f"operand = {operand}")
                if self.input_callback:
                    key = self.input_callback()  # ждёт и возвращает символ
                    self.vars[var_index] = float(ord(key)) if key else 0.0
            elif opcode == INKEY_OPCODE:
                key = self.key_getter() if self.key_getter else None
                code = ord(key) if key else 0.0
                self.stack.append(code)
            elif opcode == CUR_OPCODE:
                # Забираем два аргумента со стека (сначала Y, потом X)
                y = int(self.stack.pop())
                x = int(self.stack.pop())
                self.cursor_x = x
                self.cursor_y = y
                print(f"[CUR: x={x}, y={y}]")

            elif opcode == CLS_OP:
                color_val = self.stack.pop()
                color = self._value_to_color(color_val)
                if self.display:
                    self.display.cls(color)
                self.cursor_x = 0
                self.cursor_y = 0
            elif opcode == LINE_OP:
                color = self.stack.pop()
                y1 = self.stack.pop()
                x1 = self.stack.pop()
                y0 = self.stack.pop()
                x0 = self.stack.pop()
                # Заглушка: просто печатаем
                print(f"[LINE: x0={x0}, y0={y0}, x1={x1}, y1={y1}, color={color}]")
                if self.display:
                    self.display.line(x0,y0,x1,y1,self._value_to_color(color))
            elif opcode == HLINE_OP:
                color = self.stack.pop()
                w = self.stack.pop()
                y = self.stack.pop()
                x = self.stack.pop()
                # Заглушка: просто печатаем
                print(f"[HLINE: x={x}, y={y}, w={w}, color={color}]")
                if self.display:
                    self.display.line(x,y,x+w,y,self._value_to_color(color))
            elif opcode == VLINE_OP:
                color = self.stack.pop()
                h = self.stack.pop()
                y = self.stack.pop()
                x = self.stack.pop()
                # Заглушка: просто печатаем
                print(f"[VLINE: x={x}, y={y}, w={w}, color={color}]")
                if self.display:
                    self.display.line(x,y,x,y+h,self._value_to_color(color))
            elif opcode == RECT_OP:
                color = self.stack.pop()
                h = self.stack.pop()
                w = self.stack.pop()
                y = self.stack.pop()
                x = self.stack.pop()
                # Заглушка: просто печатаем
                print(f"[RECT: x={x}, y={y}, w={w}, h={h}, color={color}]")
                if self.display:
                    self.display.rect(x,y,w,h,self._value_to_color(color))
            elif opcode == FRECT_OP:
                color = self.stack.pop()
                h = self.stack.pop()
                w = self.stack.pop()
                y = self.stack.pop()
                x = self.stack.pop()
                # Заглушка: просто печатаем
                print(f"[FRECT: x={x}, y={y}, w={w}, h={h}, color={color}]")
                if self.display:
                    self.display.frect(x,y,w,h,self._value_to_color(color))
            elif opcode == RRECT_OP:
                color = self.stack.pop()
                r = self.stack.pop()
                h = self.stack.pop()
                w = self.stack.pop()
                y = self.stack.pop()
                x = self.stack.pop()
                # Заглушка: просто печатаем
                print(f"[RRECT: x={x}, y={y}, w={w}, h={h}, r={r}, color={color}]")
                if self.display:
                    self.display.rect(x,y,w,h,self._value_to_color(color))
            elif opcode == CIRCLE_OP:
                color = self.stack.pop()
                r = self.stack.pop()
                y = self.stack.pop()
                x = self.stack.pop()
                # Заглушка: просто печатаем
                print(f"[CIRCLE: x={x}, y={y}, r={r}, color={color}]")
                if self.display:
                    self.display.circle(x,y,r,self._value_to_color(color))
            elif opcode == FCIRCLE_OP:
                color = self.stack.pop()
                r = self.stack.pop()
                y = self.stack.pop()
                x = self.stack.pop()
                # Заглушка: просто печатаем
                print(f"[FCIRCLE: x={x}, y={y}, r={r}, color={color}]")
                if self.display:
                    self.display.fcircle(x,y,r,self._value_to_color(color))
            elif opcode == TRIANGLE_OP:
                color = self.stack.pop()
                y2 = self.stack.pop()
                x2 = self.stack.pop()
                y1 = self.stack.pop()
                x1 = self.stack.pop()
                y0 = self.stack.pop()
                x0 = self.stack.pop()
                # Заглушка: просто печатаем
                print(f"[TRIANGLE: x0={x0}, y0={y0}, x1={x1}, y1={y1}, x2={x2}, y2={y2}, color={color}]")
                if self.display:
                    self.display.triangle(x0,y0,x1,y1,x2,y2,self._value_to_color(color))
            elif opcode == FTRIANGLE_OP:
                color = self.stack.pop()
                y2 = self.stack.pop()
                x2 = self.stack.pop()
                y1 = self.stack.pop()
                x1 = self.stack.pop()
                y0 = self.stack.pop()
                x0 = self.stack.pop()
                # Заглушка: просто печатаем
                print(f"[FTRIANGLE: x0={x0}, y0={y0}, x1={x1}, y1={y1}, x2={x2}, y2={y2}, color={color}]")
                if self.display:
                    self.display.ftriangle(x0,y0,x1,y1,x2,y2,self._value_to_color(color))
            elif opcode == TEXTCOLOR_OP:
                color = self.stack.pop()
                # Преобразуем в цвет: если число — интерпретируем как RGB
                self.text_color = self._value_to_color(color)
                # Опционально: можно вызвать коллбэк для GUI
                if hasattr(self, '_on_text_color_change'):
                    self._on_text_color_change(self.text_color, self.text_bg_color)
                print(f"[TEXTCOLOR: color={color}]")
            elif opcode == TEXTCOLORB_OP:
                bcolor_val = self.stack.pop()
                color_val = self.stack.pop()
                self.text_color = self._value_to_color(color_val)
                self.text_bg_color = self._value_to_color(bcolor_val)
                if hasattr(self, '_on_text_color_change'):
                    self._on_text_color_change(self.text_color, self.text_bg_color)
                print(f"[TEXTCOLORB: color={color}, bcolor={bcolor_val}]")
            elif opcode == TEXTSIZE_OP:
                size = int(self.stack.pop())
                # Ограничиваем разумными значениями
                if size < 1:
                    size = 1
                elif size > 20:
                    size = 20
                # Предполагаем квадратный шрифт: size × size
                # Или можно использовать пропорции 5:7
                self.font_width = int(size / 1.4)
                self.font_height = size
                # Опционально: вызов коллбэка
                if hasattr(self, '_on_font_change'):
                    self._on_font_change(self.font_width, self.font_height)
            elif opcode == TONE_OP:
                duration = self.stack.pop()
                tone = self.stack.pop()
                # Заглушка: просто печатаем
                print(f"[TONE: tone={tone}, duration={duration}]")
            elif opcode == PIN_OP:
                x = self.stack.pop()
                # Заглушка: просто печатаем
                print(f"[PIN: x={x}]")
            elif opcode == SHOW_OP:
                back = self.stack.pop()
                color = self.stack.pop()
                my = int(self.stack.pop())
                mx = int(self.stack.pop())
                y = int(self.stack.pop())
                x = int(self.stack.pop())
                n = int(self.stack.pop())
                # Преобразуем цвета
                color_str = self._value_to_color(color)
                back_str = self._value_to_color(back) if back != 0 else None  # 0 = прозрачность
                if self.display and 0 <= n < len(self.sprites):
                    sprite_data = self.sprites[n]
                    self.display.draw_sprite(x, y, sprite_data, mx, my, color_str, back_str)
            elif opcode == IMAGE_OP:
                screen_index = int(self.stack.pop())
                if self.display and 0 <= screen_index < len(self.screens):
                    screen_data = self.screens[screen_index]
                    self.display.draw_screen(screen_data)
                else:
                    # Опционально: очистка экрана или ошибка
                    if self.display:
                        self.display.cls("#000000")

            elif opcode == LOAD_MAP_OP:
                map_index = int(self.stack.pop())
                if 0 <= map_index < len(self.maps):
                    self.current_map = bytearray(self.maps[map_index])  # копируем для возможности изменения
                else:
                    self.current_map = None
                print(self.current_map)

            elif opcode == GET_CELL_OP:
                y = int(self.stack.pop())
                x = int(self.stack.pop())
                if self.current_map is not None and 0 <= x < 20 and 0 <= y < 11:
                    # Карта хранится построчно: строка 0, строка 1, ...
                    index = y * 20 + x
                    value = self.current_map[index]
                    self.stack.append(float(value))
                else:
                    self.stack.append(0.0)

            elif opcode == PUT_CELL_OP:
                val = int(self.stack.pop()) & 0xFF  # младший байт
                y = int(self.stack.pop())
                x = int(self.stack.pop())
                if self.current_map is not None and 0 <= x < 20 and 0 <= y < 11:
                    index = y * 20 + x
                    self.current_map[index] = val


            elif opcode == SIN_OPCODE:
                import math
                x = self.stack.pop()
                result = math.sin(x)
                self.stack.append(result)
            elif opcode == COS_OPCODE:
                import math
                x = self.stack.pop()
                result = math.cos(x)
                self.stack.append(result)

            elif opcode == AND_OP:
                b = int(self.stack.pop())
                a = int(self.stack.pop())
                self.stack.append(float(a & b))

            elif opcode == OR_OP:
                b = int(self.stack.pop())
                a = int(self.stack.pop())
                self.stack.append(float(a | b))

            elif opcode == NOT_OP:
                a = int(self.stack.pop())
                self.stack.append(float(~a))  # 32-битное отрицание

            elif opcode == BITR_OP:
                b = int(self.stack.pop())
                a = int(self.stack.pop())
                self.stack.append(float(a >> b))

            elif opcode == BITL_OP:
                b = int(self.stack.pop())
                a = int(self.stack.pop())
                self.stack.append(float(a << b))

            else:
                raise Exception(f"Неизвестный opcode: {opcode}")

# ======================
# 8. Основная функция запуска
# ======================

def compile_and_run(basic_code: str):
    # Разбор на строки с номерами
    program_lines: Dict[int, AST] = {}
    for line in basic_code.strip().split('\n'):
        line = line.strip()
        if not line:
            continue
        # Ищем номер строки в начале
        match = re.match(r'^(\d+)\s+(.+)$', line)
        if not match:
            raise Exception(f"Неверный формат строки: '{line}' (должно быть: <номер> <команда>)")
        line_num = int(match.group(1))
        body = match.group(2)
        # Токенизация и парсинг тела строки
        tokens = tokenize_line(body)
        parser = LineParser(tokens)
        ast = parser.parse()
        program_lines[line_num] = ast

    # Компиляция
    compiler = BytecodeCompiler()
    bytecode = compiler.compile(program_lines)

    # После компиляции
    num_vars = len(compiler.var_to_index)
    vm = StackVM(num_vars)
    vm.run(bytecode)

    # Вывод байт-кода
    opnames = {
        LOAD_CONST: 'LOAD_CONST', LOAD_VAR: 'LOAD_VAR', STORE_VAR: 'STORE_VAR',
        OP_ADD: 'ADD', OP_SUB: 'SUB', OP_MUL: 'MUL', OP_DIV: 'DIV',
        EQUAL_OP: 'EQUAL_OP', NOT_EQUAL_OP: 'NOT_EQUAL_OP',
        LESS_OP: 'LESS_OP', GREATER_OP: 'GREATER_OP',
        PRINT_NUM: 'PRINT_NUM', PRINT_STRING: 'PRINT_STRING',
        JUMP_IF_FALSE: 'JUMP_IF_FALSE', JUMP: 'JUMP',
        CALL: 'CALL', INPUT_OPCODE: 'INPUT', INKEY_OPCODE: 'INKEY', RET: 'RET',
        CUR_OPCODE: 'CUR', SIN_OPCODE: 'SIN', COS_OPCODE: 'COS',

        CLS_OP: 'CLS', LINE_OP: 'LINE', HLINE_OP: 'HLINE', VLINE_OP: 'VLINE',
        RECT_OP: 'RECT', FRECT_OP: 'FRECT', RRECT_OP: 'RRECT',
        CIRCLE_OP: 'CIRCLE', FCIRCLE_OP: 'FCIRCLE', TRIANGLE_OP: 'TRIANGLE', FTRIANGLE_OP: 'FTRIANGLE',
        TEXTCOLOR_OP: 'TEXTCOLOR', TEXTCOLORB_OP: 'TEXTCOLORB', TEXTSIZE_OP: 'TEXTSIZE', #TEXTSIZE = 5x7 , 9, 12, 18, 24
        TONE_OP: 'TONE', PIN_OP: 'PIN',
        SHOW_OP: 'SHOW', IMAGE_OP: 'IMAGE'
    }
    print("Байт-код:")
    for i, (op, arg) in enumerate(bytecode):
        print(f"  {i:2}: {opnames[op]:<16} {arg}")
    print("\nВыполнение:")
    
    # Выполнение
    vm = StackVM(len(compiler.var_to_index))
    vm.run(bytecode)

def compile_basic_to_obj(basic_code: str, obj_path: str):
    """
    Компилирует BASIC-код в объектный файл .obj.
    
    Формат .obj:
      NUM_VARS: <N>
      <OPCODE> <ARG>
      ...
    """
    # Разбор на строки с номерами
    program_lines: Dict[int, AST] = {}
    for line in basic_code.strip().split('\n'):
        line = line.strip()
        if not line:
            continue
        match = re.match(r'^(\d+)\s+(.+)$', line)
        if not match:
            raise Exception(f"Неверный формат строки: '{line}' (должно быть: <номер> <команда>)")
        line_num = int(match.group(1))
        body = match.group(2)
        tokens = tokenize_line(body)
        parser = LineParser(tokens)
        ast = parser.parse()
        program_lines[line_num] = ast

    # Компиляция
    compiler = BytecodeCompiler()
    bytecode = compiler.compile(program_lines)
    num_vars = len(compiler.var_to_index)

    # Сохранение в .obj
    # Сохраняем только байт-код
    with open(obj_path, 'w', encoding='utf-8') as f:
        f.write(f"NUM_VARS: {num_vars}\n")
        for op, arg in bytecode:
            arg_str = str(arg) if arg is not None else ""
            f.write(f"{op} {arg_str}\n")

    # Сохраняем спрайты в отдельный файл
    spr_path = obj_path.replace('.obj', '.spr')
    sprites = collect_sprites(obj_path)
    if sprites:
        with open(spr_path, 'wb') as f:
            for sprite in sprites:
                f.write(sprite)  # 8 байт

    # Сохраняем экраны в отдельный файл
    scr_path = obj_path.replace('.obj', '.scr')
    screens = collect_screens(obj_path)
    if screens:
        with open(scr_path, 'wb') as f:
            for screen in screens:
                f.write(screen)  # 43200 байт RGB

    # Сбор карт: map0.txt, map1.txt, ...
    maps = []
    i = 0
    dir_path = Path(obj_path).parent
    print(f"dir_path={dir_path}")
    while True:
        map_path = os.path.join(dir_path, f"map{i}.txt")
        print(f"txt map_path={map_path}")
        if not os.path.exists(map_path):
            break
        maps.append(load_map(map_path))
        i += 1

    # Сохранение карт в отдельный файл
    map_path = obj_path.replace('.obj', '.map')
    print(f"map map_path={map_path}")
    if maps:
        with open(map_path, 'wb') as f:
            for map_data in maps:
                f.write(map_data)  # 220 байт на карту

def collect_sprites(obj_path):
    """Собирает sprite0.png, sprite1.png, ... из папки obj_path"""
    dir_path = os.path.dirname(obj_path) or "."
    sprites = []
    i = 0
    while True:
        path = os.path.join(dir_path, f"sprite{i}.png")
        if not os.path.exists(path):
            break
        sprites.append(load_sprite(path))
        i += 1
    return sprites

def collect_screens(obj_path):
    """Собирает screen0.png, screen1.png, ..."""
    dir_path = os.path.dirname(obj_path) or "."
    screens = []
    i = 0
    while True:
        path = os.path.join(dir_path, f"screen{i}.png")
        if not os.path.exists(path):
            break
        screens.append(load_screen(path))
        i += 1
    return screens

def load_sprite(path):
    """Загружает 8x8 монохромный спрайт → 8 байт"""
    img = Image.open(path).convert('1')  # ч/б
    if img.size != (8, 8):
        raise ValueError(f"Спрайт {path} должен быть 8x8")
    
    sprite = bytearray(8)
    for y in range(8):
        for x in range(8):
            if img.getpixel((x, y)):
                sprite[y] |= (1 << (7 - x))  # слева направо
    return bytes(sprite)

def load_screen(path):
    """Загружает 160x90 экран → 43200 байт RGB"""
    img = Image.open(path).convert('RGB')
    if img.size != (160, 90):
        raise ValueError(f"Экран {path} должен быть 160x90")
    
    pixels = img.tobytes()  # 160*90*3 = 43200 байт
    return pixels

def load_map(path):
    """Загружает карту из текстового файла → 220 байт"""
    with open(path, 'r', encoding='utf-8') as f:
        lines = [line.rstrip('\n\r') for line in f.readlines()]
    
    if len(lines) != 11:
        raise ValueError(f"Карта {path} должна иметь 11 строк")
    
    map_data = bytearray()
    for i, line in enumerate(lines):
        if len(line) != 20:
            raise ValueError(f"Строка {i+1} в {path} должна быть 20 символов")
        map_data.extend(line.encode('utf-8'))
    
    return bytes(map_data)  # 220 байт

def load_obj_file(obj_path):
    """
    Загружает .obj файл и возвращает (num_vars, bytecode).
    """
    bytecode = []
    num_vars = 0

    with open(obj_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    if not lines or not lines[0].startswith("NUM_VARS:"):
        raise Exception("Неверный формат .obj: отсутствует NUM_VARS")

    num_vars = int(lines[0].split(':')[1].strip())

    for line in lines[1:]:
        line = line.strip()
        if not line:
            continue
        parts = line.split(' ', 1)
        op = int(parts[0])
        arg = parts[1] if len(parts) > 1 and parts[1] != "" else None
        if arg is not None:
            try:
                if '.' in arg:
                    arg = float(arg)
                else:
                    arg = int(arg)
            except ValueError:
                pass  # оставляем строку (например, для PRINT_STRING)
        bytecode.append((op, arg))

    return num_vars, bytecode
