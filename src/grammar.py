"""EBNF-грамматика учебного конфигурационного языка для lark."""

GRAMMAR = r"""
start: decl* value

decl: "set" NAME "=" value ";"
value: NUMBER | dict | lookup
dict: "@{" pair* "}"
pair: NAME "=" value ";"
lookup: "?(" NAME ")"

NAME: /[_a-z]+/
NUMBER: /-?(\d+\.\d*|\.\d+|\d+)([eE][-+]?\d+)?/

%ignore /[ \t\r\n]+/
%ignore /![^\n]*/
%ignore /--\[\[[\s\S]*?\]\]/
"""