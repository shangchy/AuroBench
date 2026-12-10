from solution import is_bst


class Node:
    def __init__(self, val, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right


def test_is_bst():
    assert is_bst(None)
    assert is_bst(Node(2, Node(1), Node(3)))
    assert not is_bst(Node(2, Node(3), Node(1)))
