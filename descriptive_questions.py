# descriptive_questions.py
"""
Descriptive Question Bank with Reference Answers
Organized by difficulty levels (1-5) based on Bloom's Taxonomy
"""

import random
from typing import List, Dict, Optional


# Descriptive question bank organized by difficulty (1-5)
# Each question has reference answer(s) and keywords for evaluation

DESCRIPTIVE_QUESTIONS = {
    1: [  # Level 1: Remember - Recall facts and basic concepts
        {
            "question": "What is Python?",
            "reference_answer": "Python is a high-level, interpreted programming language known for its simplicity and readability.",
            "keywords": ["high-level", "interpreted", "programming language", "simple", "readable"],
            "alternative_answers": [
                "Python is a programming language that is easy to learn and widely used.",
                "Python is an interpreted, high-level general-purpose programming language."
            ]
        },
        {
            "question": "Define a variable in programming.",
            "reference_answer": "A variable is a named storage location in memory that holds a value which can be changed during program execution.",
            "keywords": ["storage", "memory", "value", "named", "location"],
            "alternative_answers": [
                "A variable is a container for storing data values.",
                "A variable is a symbolic name for a memory location that stores data."
            ]
        },
        {
            "question": "What is a function?",
            "reference_answer": "A function is a reusable block of code that performs a specific task and can be called multiple times in a program.",
            "keywords": ["reusable", "block", "code", "task", "called"],
            "alternative_answers": [
                "A function is a named section of code that performs a particular operation.",
                "A function is a self-contained module of code that accomplishes a specific task."
            ]
        },
        {
            "question": "What does HTTP stand for?",
            "reference_answer": "HTTP stands for Hypertext Transfer Protocol, which is the foundation of data communication on the World Wide Web.",
            "keywords": ["Hypertext", "Transfer", "Protocol", "web", "communication"],
            "alternative_answers": [
                "HTTP is Hypertext Transfer Protocol used for web communications."
            ]
        },
        {
            "question": "What is a database?",
            "reference_answer": "A database is an organized collection of structured data stored electronically in a computer system.",
            "keywords": ["organized", "collection", "data", "stored", "electronic"],
            "alternative_answers": [
                "A database is a system for storing and organizing information.",
                "A database is a structured set of data held in a computer."
            ]
        }
    ],

    2: [  # Level 2: Understand - Explain ideas or concepts
        {
            "question": "Explain how a for loop works in Python.",
            "reference_answer": "A for loop in Python iterates over a sequence (like a list or range) and executes a block of code for each item in the sequence. The loop continues until all items have been processed.",
            "keywords": ["iterates", "sequence", "executes", "block", "items"],
            "alternative_answers": [
                "A for loop repeats a set of instructions for each element in a collection.",
                "For loops traverse through sequences and run code for each element."
            ]
        },
        {
            "question": "Describe the difference between a list and a tuple in Python.",
            "reference_answer": "A list is a mutable ordered sequence that can be modified after creation, while a tuple is an immutable ordered sequence that cannot be changed once created. Lists use square brackets [] and tuples use parentheses ().",
            "keywords": ["mutable", "immutable", "ordered", "sequence", "modified", "changed"],
            "alternative_answers": [
                "Lists can be changed after creation (mutable), but tuples cannot (immutable).",
                "The main difference is that lists are changeable while tuples are fixed."
            ]
        },
        {
            "question": "Explain what object-oriented programming is.",
            "reference_answer": "Object-oriented programming (OOP) is a programming paradigm based on the concept of objects, which contain data (attributes) and code (methods). OOP organizes software design around data and objects rather than functions and logic.",
            "keywords": ["paradigm", "objects", "data", "attributes", "methods", "encapsulation"],
            "alternative_answers": [
                "OOP is a programming approach that uses objects containing both data and methods.",
                "Object-oriented programming structures code around objects that bundle data and functionality."
            ]
        },
        {
            "question": "Describe what recursion means in programming.",
            "reference_answer": "Recursion is a programming technique where a function calls itself to solve a problem by breaking it down into smaller, similar subproblems. Each recursive call works on a simpler version until reaching a base case.",
            "keywords": ["function", "calls itself", "subproblems", "base case", "smaller"],
            "alternative_answers": [
                "Recursion is when a function calls itself repeatedly to solve a problem.",
                "Recursion involves a function invoking itself with simpler inputs until a stopping condition."
            ]
        },
        {
            "question": "Explain the purpose of version control systems like Git.",
            "reference_answer": "Version control systems track changes to files over time, allowing multiple people to collaborate on projects, revert to previous versions, and maintain a history of modifications. Git enables developers to work on different features simultaneously without conflicts.",
            "keywords": ["track", "changes", "collaborate", "history", "versions", "revert"],
            "alternative_answers": [
                "Git helps manage code changes and enables team collaboration on software projects.",
                "Version control tracks file modifications and facilitates collaborative development."
            ]
        }
    ],

    3: [  # Level 3: Apply - Use information in new situations
        {
            "question": "How would you use a dictionary in Python to count word occurrences in a text?",
            "reference_answer": "You would split the text into words, then iterate through each word. For each word, check if it exists as a key in the dictionary. If yes, increment its count; if no, add it with count 1. This creates a word-to-frequency mapping.",
            "keywords": ["split", "iterate", "dictionary", "key", "count", "increment", "frequency"],
            "alternative_answers": [
                "Loop through words and use dictionary keys to store words with values as their counts.",
                "Create a dictionary where words are keys and their occurrence counts are values by iterating through the text."
            ]
        },
        {
            "question": "Demonstrate how you would handle a division by zero error in Python.",
            "reference_answer": "Use a try-except block to catch the ZeroDivisionError exception. Place the division operation in the try block, and handle the error in the except block by providing an appropriate error message or alternative action.",
            "keywords": ["try", "except", "ZeroDivisionError", "exception", "catch", "handle"],
            "alternative_answers": [
                "Wrap the division in try-except and catch ZeroDivisionError to prevent crashes.",
                "Use exception handling with try-except to gracefully manage division by zero."
            ]
        },
        {
            "question": "How would you remove duplicates from a list in Python?",
            "reference_answer": "Convert the list to a set, which automatically removes duplicates since sets only contain unique elements, then convert it back to a list. Alternatively, use a loop to add only unique items to a new list, or use list comprehension with conditional logic.",
            "keywords": ["set", "unique", "convert", "duplicates", "remove"],
            "alternative_answers": [
                "Use set() to remove duplicates: list(set(my_list)).",
                "Convert to set and back to list, or loop through and keep only unique values."
            ]
        },
        {
            "question": "Apply the concept of inheritance to create a Student class from a Person class.",
            "reference_answer": "Create a Person class with basic attributes like name and age. Then create a Student class that inherits from Person using class Student(Person), adding student-specific attributes like student_id and grade. The Student class automatically gets Person's attributes and can have its own additional features.",
            "keywords": ["inherit", "class", "Person", "Student", "attributes", "extends"],
            "alternative_answers": [
                "Define Student as a child of Person to reuse its properties while adding student-specific fields.",
                "Use inheritance syntax class Student(Person) to extend Person with student attributes."
            ]
        },
        {
            "question": "How would you implement a simple sorting algorithm to order numbers?",
            "reference_answer": "Implement bubble sort by repeatedly comparing adjacent elements and swapping them if they are in the wrong order. Iterate through the list multiple times until no more swaps are needed, indicating the list is sorted.",
            "keywords": ["compare", "adjacent", "swap", "iterate", "sorted", "bubble sort"],
            "alternative_answers": [
                "Use bubble sort: compare neighbors, swap if needed, repeat until sorted.",
                "Implement selection sort or bubble sort by comparing and rearranging elements."
            ]
        }
    ],

    4: [  # Level 4: Analyze - Draw connections and distinguish between parts
        {
            "question": "Analyze the time complexity differences between linear search and binary search.",
            "reference_answer": "Linear search has O(n) time complexity as it checks each element sequentially, while binary search has O(log n) complexity because it divides the search space in half each iteration. Binary search is faster but requires the data to be sorted first. Linear search works on unsorted data but is slower for large datasets.",
            "keywords": ["O(n)", "O(log n)", "complexity", "sequential", "divide", "sorted", "faster"],
            "alternative_answers": [
                "Linear search is O(n) checking each item, binary is O(log n) halving the search space each time.",
                "Binary search is logarithmic and faster than linear's sequential approach, but needs sorted data."
            ]
        },
        {
            "question": "Compare and contrast lists and dictionaries in Python in terms of use cases.",
            "reference_answer": "Lists are best for ordered collections where position matters and you need to iterate sequentially. Dictionaries excel at fast lookups by key and storing associated key-value pairs. Lists have O(n) lookup by value, while dictionaries have O(1) lookup by key. Use lists for sequences, dictionaries for mappings.",
            "keywords": ["ordered", "key-value", "lookup", "O(n)", "O(1)", "sequential", "mapping"],
            "alternative_answers": [
                "Lists maintain order for sequences, dictionaries provide fast key-based access for mappings.",
                "Use lists when order matters and iteration is common; use dicts for quick lookups by key."
            ]
        },
        {
            "question": "Examine why recursive solutions might be less efficient than iterative ones.",
            "reference_answer": "Recursive solutions can be less efficient due to function call overhead, as each recursive call adds a new frame to the call stack. This consumes more memory and processing time compared to iteration. Recursion risks stack overflow with deep recursion. However, recursion can be more elegant and easier to understand for certain problems.",
            "keywords": ["overhead", "call stack", "memory", "stack overflow", "iteration", "efficient"],
            "alternative_answers": [
                "Recursion uses more memory with call stack frames and has overhead versus simple loops.",
                "Each recursive call adds stack overhead, making it slower and more memory-intensive than iteration."
            ]
        },
        {
            "question": "Analyze how database indexing improves query performance.",
            "reference_answer": "Database indexes create a data structure (like a B-tree) that allows quick lookup of rows based on indexed column values. Instead of scanning the entire table (O(n)), the database can use the index to locate relevant rows in logarithmic time O(log n). However, indexes consume extra storage space and slow down insert/update operations.",
            "keywords": ["B-tree", "lookup", "scan", "O(log n)", "storage", "performance"],
            "alternative_answers": [
                "Indexes speed up searches by creating ordered structures, avoiding full table scans.",
                "Database indexes enable faster queries by organizing data for quick access, at the cost of storage."
            ]
        },
        {
            "question": "Compare the advantages and disadvantages of microservices versus monolithic architecture.",
            "reference_answer": "Microservices allow independent deployment and scaling of services, better fault isolation, and technology diversity, but add complexity in deployment and inter-service communication. Monolithic architecture is simpler to develop and deploy initially but becomes harder to scale and maintain as the application grows. Microservices suit large teams and complex systems.",
            "keywords": ["independent", "deployment", "scaling", "isolation", "complexity", "monolithic"],
            "alternative_answers": [
                "Microservices enable flexible scaling and isolation but are more complex than monolithic systems.",
                "Monoliths are simpler but less scalable; microservices scale better but add operational overhead."
            ]
        }
    ],

    5: [  # Level 5: Evaluate/Create - Justify and generate solutions
        {
            "question": "Evaluate whether to use NoSQL or SQL database for a social media application and justify your choice.",
            "reference_answer": "For a social media application, NoSQL (like MongoDB or Cassandra) would be more suitable because it handles unstructured data well, scales horizontally easily, and provides flexible schemas for diverse content types like posts, images, and comments. It also offers better performance for high-volume read/write operations typical in social media. SQL databases work better for applications requiring complex transactions and strict data consistency, which are less critical in social media where eventual consistency is acceptable.",
            "keywords": ["NoSQL", "scalability", "unstructured", "flexible", "horizontal", "performance", "consistency"],
            "alternative_answers": [
                "NoSQL is better for social media due to scalability, flexible data models, and handling high traffic.",
                "Choose NoSQL for easier scaling and flexibility with varied content types in social media platforms."
            ]
        },
        {
            "question": "Design an algorithm to detect if a linked list has a cycle and explain your approach.",
            "reference_answer": "Use Floyd's cycle detection algorithm (tortoise and hare) with two pointers moving at different speeds. The slow pointer moves one step at a time, while the fast pointer moves two steps. If there's a cycle, the fast pointer will eventually meet the slow pointer inside the cycle. If the fast pointer reaches null, there's no cycle. This approach has O(n) time complexity and O(1) space complexity.",
            "keywords": ["Floyd's", "two pointers", "slow", "fast", "cycle", "meet", "O(n)", "O(1)"],
            "alternative_answers": [
                "Use two pointers at different speeds; they'll meet if there's a cycle in the linked list.",
                "Implement tortoise and hare algorithm where fast pointer catches slow if cycle exists."
            ]
        },
        {
            "question": "Propose a caching strategy for an e-commerce website to improve performance and justify your choices.",
            "reference_answer": "Implement a multi-layer caching strategy: (1) Browser caching for static assets like images and CSS, (2) CDN caching for product images and static content distributed globally, (3) Redis/Memcached for frequently accessed data like product details and shopping cart data, (4) Database query result caching. Use cache invalidation strategies like TTL (time-to-live) for product prices and LRU (least recently used) for general data. This reduces database load, decreases page load times, and improves scalability.",
            "keywords": ["multi-layer", "CDN", "Redis", "Memcached", "TTL", "LRU", "invalidation", "static"],
            "alternative_answers": [
                "Use CDN for static content, Redis for dynamic data, and browser caching with proper invalidation.",
                "Implement tiered caching: browser, CDN, application-level, and database caching with TTL."
            ]
        },
        {
            "question": "Create a solution for handling concurrent access to shared resources in a multi-threaded application.",
            "reference_answer": "Use synchronization mechanisms like locks (mutex), semaphores, or read-write locks to control access to shared resources. Implement thread-safe data structures or use atomic operations where possible. Consider using thread pools to limit concurrent threads and prevent resource exhaustion. For databases, use transaction isolation levels and optimistic/pessimistic locking. Always acquire locks in a consistent order to prevent deadlocks, and use try-finally blocks to ensure locks are released.",
            "keywords": ["lock", "mutex", "semaphore", "synchronization", "thread-safe", "atomic", "deadlock"],
            "alternative_answers": [
                "Apply locks and synchronization primitives to serialize access to shared data in threads.",
                "Use mutexes, semaphores, and proper locking strategies to manage concurrent resource access."
            ]
        },
        {
            "question": "Evaluate different approaches for implementing authentication in a web application and recommend the best practice.",
            "reference_answer": "The best practice is to use token-based authentication with JWT (JSON Web Tokens) or OAuth 2.0 for APIs and modern web apps. This approach is stateless, scalable, and works well with microservices. Implement HTTPS for all communications, use secure password hashing (bcrypt or Argon2), enable multi-factor authentication (MFA), implement rate limiting to prevent brute force attacks, and use short-lived access tokens with refresh tokens. Session-based authentication works for traditional web apps but doesn't scale as well. Avoid storing passwords in plain text or using weak hashing algorithms.",
            "keywords": ["JWT", "OAuth", "token", "stateless", "HTTPS", "bcrypt", "MFA", "hashing"],
            "alternative_answers": [
                "Use JWT/OAuth with HTTPS, strong password hashing, MFA, and token rotation for security.",
                "Implement token-based auth with secure protocols, password hashing, and MFA for best practices."
            ]
        }
    ]
}


def get_descriptive_question(difficulty: int, history: List[Dict] = None) -> Dict:
    """
    Get a descriptive question for the specified difficulty level.

    Args:
        difficulty: Difficulty level (1-5)
        history: Previous Q&A history to avoid repetition

    Returns:
        Dict containing question data
    """
    # Clamp difficulty to valid range
    difficulty = max(1, min(5, difficulty))

    # Get questions for this difficulty
    questions = DESCRIPTIVE_QUESTIONS.get(difficulty, DESCRIPTIVE_QUESTIONS[1])

    # Filter out recently asked questions
    if history:
        recent_questions = [item.get('question', '') for item in history[-5:]]
        available_questions = [
            q for q in questions if q['question'] not in recent_questions]

        # If all questions were used, reset to all questions
        if not available_questions:
            available_questions = questions
    else:
        available_questions = questions

    # Select a random question
    selected = random.choice(available_questions)

    # Add difficulty level to the returned data
    selected['difficulty'] = difficulty

    return selected


def get_reference_answer(question_text: str, difficulty: int = None) -> Optional[str]:
    """
    Get reference answer for a specific question.

    Args:
        question_text: The question text
        difficulty: Optional difficulty level to narrow search

    Returns:
        Reference answer string or None if not found
    """
    if difficulty:
        questions = DESCRIPTIVE_QUESTIONS.get(difficulty, [])
        for q in questions:
            if q['question'].lower() == question_text.lower():
                return q['reference_answer']
    else:
        # Search all difficulty levels
        for diff_level in DESCRIPTIVE_QUESTIONS:
            for q in DESCRIPTIVE_QUESTIONS[diff_level]:
                if q['question'].lower() == question_text.lower():
                    return q['reference_answer']

    return None


if __name__ == "__main__":
    print("=" * 80)
    print("DESCRIPTIVE QUESTION BANK - SAMPLE QUESTIONS")
    print("=" * 80)

    for difficulty in range(1, 6):
        print(f"\n### DIFFICULTY LEVEL {difficulty} ###")
        question = get_descriptive_question(difficulty)
        print(f"Question: {question['question']}")
        print(f"Reference Answer: {question['reference_answer'][:100]}...")
        print(f"Keywords: {', '.join(question['keywords'][:5])}")
