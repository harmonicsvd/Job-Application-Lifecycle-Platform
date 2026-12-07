/**
 * Error handling utility for SNIFF frontend
 * Normalizes errors from FastAPI backend and provides user-friendly messages
 */

export const ERROR_TYPES = {
  GMAIL_QUOTA_EXCEEDED: 'gmail_quota_exceeded',
  GROQ_QUOTA_EXCEEDED: 'groq_quota_exceeded',
  AUTHENTICATION_FAILED: 'authentication_failed',
  NETWORK_ERROR: 'network_error',
  UNKNOWN_ERROR: 'unknown_error',
};

export const ERROR_SUBTYPES = {
  TPM: 'tpm', // Tokens per minute
  TPD: 'tpd', // Tokens per day
};

/**
 * @typedef {Object} NormalizedError
 * @property {string} type - Error type
 * @property {string|null} subtype - Error subtype (e.g., 'tpm', 'tpd')
 * @property {string} message - User-friendly error message
 * @property {number|null} statusCode - HTTP status code
 * @property {number} savedCount - Number of items saved before error
 * @property {Array} applications - Partial results
 * @property {Error} originalError - Original error object
 */

/**
 * Normalize error from Axios response or network error
 * @param {Error} error - The caught error
 * @returns {NormalizedError} Normalized error object
 */
export const normalizeError = (error) => {
  // Network error (no response)
  if (!error.response) {
    return {
      type: ERROR_TYPES.NETWORK_ERROR,
      message: 'Network error. Please check your connection and try again.',
      statusCode: null,
      originalError: error,
    };
  }

  const { status, data } = error.response;

  // Handle FastAPI detail responses (can be string or object)
  let errorType = data?.error_type || ERROR_TYPES.UNKNOWN_ERROR;
  let errorSubtype = data?.error_subtype || null;
  let userMessage = 'An error occurred. Please try again.';

  // Extract message from backend response
  // Handle string message
  if (typeof data?.message === 'string') {
    userMessage = data.message;
  }
  // Handle object message (FastAPI detail object)
  else if (typeof data?.message === 'object' && data?.message?.message) {
    userMessage = data.message.message;
  }
  // Handle string detail
  else if (typeof data?.detail === 'string') {
    userMessage = data.detail;
  }
  // Handle object detail
  else if (typeof data?.detail === 'object' && data?.detail?.message) {
    userMessage = data.detail.message;
  }

  // If error_type is not in our known types, treat as unknown
  if (!Object.values(ERROR_TYPES).includes(errorType)) {
    errorType = ERROR_TYPES.UNKNOWN_ERROR;
  }

  return {
    type: errorType,
    subtype: errorSubtype,
    message: userMessage,
    statusCode: status,
    savedCount: data?.saved_count || 0,
    applications: data?.applications || [],
    originalError: error,
  };
};

/**
 * Get user-friendly message for specific error types
 * @param {Object} normalizedError - Normalized error from normalizeError
 * @returns {string} User-friendly error message
 */
export const getUserMessage = (normalizedError) => {
  const { type, subtype, message, savedCount } = normalizedError;

  switch (type) {
    case ERROR_TYPES.GMAIL_QUOTA_EXCEEDED:
      if (savedCount > 0) {
        return `Processed ${savedCount} emails before hitting quota. Wait a few minutes and try again.`;
      }
      return 'Gmail quota exceeded. Wait a few minutes and try again.';

    case ERROR_TYPES.GROQ_QUOTA_EXCEEDED:
      if (subtype === ERROR_SUBTYPES.TPM) {
        if (savedCount > 0) {
          return `Processed ${savedCount} emails. Rate limit reached. Wait a moment and try again.`;
        }
        return 'Rate limit reached. Wait a moment and try again.';
      } else if (subtype === ERROR_SUBTYPES.TPD) {
        if (savedCount > 0) {
          return `Processed ${savedCount} emails. Daily quota exceeded. Wait for reset or change API key.`;
        }
        return 'Daily quota exceeded. Wait for reset or change API key.';
      } else {
        if (savedCount > 0) {
          return `Processed ${savedCount} emails before hitting quota. Change your API key or wait for the quota to reset.`;
        }
        return 'Groq quota exceeded. Change your API key or wait for the quota to reset.';
      }

    case ERROR_TYPES.AUTHENTICATION_FAILED:
      return 'Authentication failed. Please log in again.';

    case ERROR_TYPES.NETWORK_ERROR:
      return 'Network error. Please check your connection and try again.';

    default:
      // Use the backend message if available, otherwise use a generic message
      // Ensure message is always a string
      if (typeof message === 'string') {
        return message;
      }
      if (message && typeof message === 'object') {
        return message.toString();
      }
      return 'An error occurred. Please try again.';
  }
};

/**
 * Determine if error should show success toast (partial success)
 * @param {Object} normalizedError - Normalized error
 * @returns {boolean}
 */
export const isPartialSuccess = (normalizedError) => {
  return normalizedError.savedCount > 0;
};

/**
 * Get toast configuration for an error
 * @param {Object} normalizedError - Normalized error
 * @returns {Object} Toast configuration
 */
export const getToastConfig = (normalizedError) => {
  const { type, subtype, savedCount } = normalizedError;
  const message = getUserMessage(normalizedError);
  const partialSuccess = isPartialSuccess(normalizedError);

  // Generate unique ID based on error type and subtype
  const toastId = `${type}${subtype ? `-${subtype}` : ''}${partialSuccess ? '-partial' : '-error'}`;

  return {
    id: toastId,
    message,
    type: partialSuccess ? 'success' : 'error',
    duration: Infinity, // Keep toast visible until user closes it
  };
};
