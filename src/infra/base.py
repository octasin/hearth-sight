class InfraModule:
    def __init__(self):
        self._error = object()

    def is_error(self, value):
        return isinstance(value, tuple) and value and value[0] is self._error

    def error_message(self, value):
        if not self.is_error(value):
            raise TypeError(f"not an error value: {value!r}")
        return value[1]

    def _err(self, msg):
        return (self._error, msg)

    def _bubble(self, value, other):
        if other.is_error(value):
            return self._err(other.error_message(value))
        return value
