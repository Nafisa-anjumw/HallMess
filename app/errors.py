class AppError(Exception):
    status = 400
    def __init__(self, message=""):
        super().__init__(message)
        self.message = message

class NotFound(AppError): status = 404
class Invalid(AppError): status = 422
class CutoffPassed(AppError): status = 409
class PaymentFailed(AppError): status = 402
