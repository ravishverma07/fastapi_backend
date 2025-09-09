class ResponseStatus(object):
    USER_EXISTS: str = "User already exists!"
    DATA_NOT_FOUND: str = "data not found!"
    INVALID_CRED: str = "Could not validate token credentials."
    INVALID_USERNAME: str = "Incorrect email, Please try again!"
    INVALID_PASSWORD: str = "Password does not match!"
    PASSOWRD_UPDATED: str = "Password updated successfully!"
    HOSPITAL_EXISTS: str = "Hospital already exists!"
    INVALID_USER_ID: str = "Invalid User ID"
    INVALID_HOSPITAL_ID: str = "Invalid hospital ID"
    HOSPITAL_NOT_FOUND: str = "No hospital found with this ID"
    CPT_CODE_EXISTS: str = "CPT-Code already exists!"
    DATA_NOT_SAVED: str = "Something went wrong, Please try again!"
    INVALID_CPT_ID: str = "Invalid CPT Code ID"
    DIAGNOSE_CODE_EXISTS: str = "Diagnose-Code already exists!"
    INVALID_DIAGNOSE_ID: str = "Invalid Diagnose Code ID"
    DATA_SAVED: str = "Data saved successfully!"
    PERMISSION_DENIED: str = "You are not a authorized user to perform this action!"
    PASSWORD_UPDATE_FAILED: str = "Something went wrong!! Password updation faild. "
    ACTION_DENIED: str = "You can't perform this action!"


response_status: ResponseStatus = ResponseStatus()
