"""
Python Programming Language Context and Documentation

This module contains comprehensive Python programming language documentation
to be used by the LLM for generating Python questions and evaluating Python code answers.
"""

PYTHON_CONTEXT = """
# Python Programming Language - Comprehensive Reference

## Core Concepts

Python is a high-level, interpreted programming language known for its simplicity and readability.
Python uses indentation to define code blocks (4 spaces or 1 tab standard).

### Syntax Basics
- Statements end with a newline (no semicolons required)
- Comments start with #
- Multi-line strings use triple quotes: \"\"\" or '''
- Variables don't need type declaration
- Python is dynamically typed

### Variables and Naming Conventions
- Variable names: letters, digits, underscore
- Cannot start with a digit
- Case sensitive
- Convention: snake_case for variables and functions
- Convention: PascalCase for classes

## Data Types

### Numeric Types
- int: Integers (e.g., 5, -10, 1000)
- float: Floating point numbers (e.g., 3.14, -0.5, 2.0)
- complex: Complex numbers (e.g., 3+4j)

### Strings
- str: Sequence of characters enclosed in 'single' or "double" quotes
- String methods: .upper(), .lower(), .strip(), .split(), .join(), .replace(), .find(), .count()
- String formatting: f-strings (f"Hello {name}"), .format(), % formatting
- Indexing: string[0] for first character, string[-1] for last
- Slicing: string[start:end:step]

### Boolean and None
- bool: True or False (capitalized)
- None: Represents absence of value (similar to null)
- Truthy values: non-zero numbers, non-empty strings/lists, etc.
- Falsy values: 0, empty strings/lists, None, False

### Type Conversion
- int(), float(), str(), bool(), list(), dict(), tuple(), set()
- Type checking: isinstance(obj, type)

## Data Structures

### Lists
- Ordered, mutable sequences: [1, 2, 3]
- Methods: .append(), .extend(), .insert(), .remove(), .pop(), .index(), .count(), .sort(), .reverse()
- List comprehension: [x*2 for x in range(5)]
- Indexing and slicing same as strings

### Tuples
- Ordered, immutable sequences: (1, 2, 3) or 1, 2, 3
- Cannot modify after creation
- Useful for fixed collections

### Dictionaries
- Key-value pairs: {'key': 'value', 'name': 'Alice'}
- Methods: .get(), .keys(), .values(), .items(), .update(), .pop(), .clear()
- Dictionary comprehension: {k: v*2 for k, v in dict.items()}
- Access: dict['key'] or dict.get('key', default)

### Sets
- Unordered, unique elements: {1, 2, 3}
- Methods: .add(), .remove(), .discard(), .union(), .intersection(), .difference()
- Set comprehension: {x for x in range(10) if x % 2 == 0}

## Control Flow

### Conditional Statements
```python
if condition:
    # code block
elif other_condition:
    # code block
else:
    # code block
```

### Loops
```python
# for loop
for item in iterable:
    # code block

# while loop
while condition:
    # code block

# range usage
for i in range(5):        # 0 to 4
for i in range(2, 10):    # 2 to 9
for i in range(0, 10, 2): # 0 to 9, step 2
```

### Loop Control
- break: Exit the loop immediately
- continue: Skip to next iteration
- pass: Placeholder (do nothing)
- else clause with loops: executes if loop completes normally (no break)

### Ternary Operators
```python
result = value_if_true if condition else value_if_false
```

## Functions

### Function Definition
```python
def function_name(parameter1, parameter2=default_value):
    '''Docstring describing the function'''
    # function body
    return value
```

### Parameters and Arguments
- Positional arguments: required, in order
- Default arguments: optional with default values
- Keyword arguments: passed by name
- *args: variable positional arguments (tuple)
- **kwargs: variable keyword arguments (dict)

### Return Statements
- return value: Returns a value
- return: Returns None
- Multiple returns: return value1, value2 (returns tuple)

### Lambda Functions
```python
lambda x: x * 2
# Equivalent to:
def double(x):
    return x * 2
```

### Scope and Namespaces
- Local scope: variables inside functions
- Global scope: variables at module level
- global keyword: modify global variable inside function
- nonlocal keyword: modify enclosing function's variable

### Decorators
```python
def decorator(func):
    def wrapper(*args, **kwargs):
        # code before
        result = func(*args, **kwargs)
        # code after
        return result
    return wrapper

@decorator
def my_function():
    pass
```

## Object-Oriented Programming

### Classes and Objects
```python
class ClassName:
    class_variable = value
    
    def __init__(self, param1, param2):
        self.instance_var1 = param1
        self.instance_var2 = param2
    
    def method(self):
        return self.instance_var1
```

### Methods and Attributes
- Instance methods: operate on instance (self)
- Class methods: operate on class (@classmethod)
- Static methods: don't need self/cls (@staticmethod)
- Instance attributes: self.attribute
- Class attributes: ClassName.attribute

### Inheritance
```python
class ChildClass(ParentClass):
    def __init__(self, param1, param2):
        super().__init__(param1)
        self.param2 = param2
```

### Special Methods
- __init__(): Constructor
- __str__(): String representation (str())
- __repr__(): Developer representation
- __len__(): Length (len())
- __getitem__(): Indexing (obj[key])
- __setitem__(): Assignment (obj[key] = value)

### Encapsulation
- Public: no prefix
- Protected: single underscore (_attribute)
- Private: double underscore (__attribute, name mangling)

## Modules and Packages

### Import Statements
```python
import module
from module import function
from module import function as alias
from module import *
import package.module
```

### Standard Library Overview
- os: Operating system interface
- sys: System-specific parameters
- math: Mathematical functions
- datetime: Date and time handling
- json: JSON encoder/decoder
- re: Regular expressions
- random: Random number generation
- collections: Specialized container datatypes

### Creating Modules
- Any .py file is a module
- Module name is filename without .py
- __name__ == '__main__' for script execution

### Package Structure
```
package/
    __init__.py
    module1.py
    module2.py
```

## Error Handling

### Try/Except Blocks
```python
try:
    # code that might raise exception
    result = 10 / 0
except ZeroDivisionError:
    # handle specific exception
    print("Cannot divide by zero")
except Exception as e:
    # handle any exception
    print(f"Error: {e}")
else:
    # executed if no exception
    print("Success")
finally:
    # always executed
    print("Cleanup")
```

### Common Exception Types
- ValueError: Invalid value
- TypeError: Wrong type
- IndexError: Index out of range
- KeyError: Key not found
- AttributeError: Attribute doesn't exist
- NameError: Name not defined
- ZeroDivisionError: Division by zero

### Raising Exceptions
```python
raise ValueError("Invalid input")
raise Exception("Custom error message")
```

## File Operations

### Reading and Writing Files
```python
# Reading
with open('file.txt', 'r') as f:
    content = f.read()
    # or f.readline(), f.readlines()

# Writing
with open('file.txt', 'w') as f:
    f.write("content")

# Appending
with open('file.txt', 'a') as f:
    f.write("content")
```

### File Modes
- 'r': Read (default, text mode)
- 'w': Write (overwrites existing)
- 'a': Append
- 'x': Exclusive creation
- 'b': Binary mode ('rb', 'wb')
- '+': Read and write ('r+', 'w+')

### Context Managers (with statements)
- Automatically handle file closing
- Can be used with custom objects implementing __enter__ and __exit__

## Advanced Topics

### Generators and yield
```python
def generator():
    for i in range(5):
        yield i

gen = generator()
next(gen)  # Returns 0, then 1, 2, 3, 4
```

### Iterators
- Objects with __iter__() and __next__() methods
- Used in for loops
- iter() and next() built-in functions

### Comprehensions
```python
# List comprehension
[x*2 for x in range(5) if x % 2 == 0]

# Dictionary comprehension
{k: v*2 for k, v in dict.items()}

# Set comprehension
{x for x in range(10) if x % 2 == 0}

# Generator comprehension (not a list)
(x*2 for x in range(5))
```

### Unpacking and Packing
```python
# Unpacking
a, b, c = [1, 2, 3]
first, *rest = [1, 2, 3, 4]

# Packing
def func(*args, **kwargs):
    pass

# Extended unpacking
a, *middle, b = [1, 2, 3, 4, 5]
```

## Best Practices and Idioms

- Use list comprehensions for simple transformations
- Prefer f-strings for string formatting (Python 3.6+)
- Use context managers (with statements) for resource management
- Follow PEP 8 style guide
- Use meaningful variable and function names
- Write docstrings for functions and classes
- Handle exceptions explicitly
- Use enumerate() for index-value pairs: for i, item in enumerate(items)
- Use zip() for parallel iteration: for a, b in zip(list1, list2)
- Use collections.defaultdict, Counter when appropriate
"""

