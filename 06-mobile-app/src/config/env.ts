// Configuração de ambiente da aplicação
// A URL base do OTP é obtida do .env (EXPO_PUBLIC_OTP_API_URL) ou fallback para localhost
export const ENV = {
  OTP_API_URL: process.env.EXPO_PUBLIC_OTP_API_URL || 'http://localhost:8080',
  MAP_INITIAL_REGION: {
    latitude: -21.7944,
    longitude: -48.1756,
    latitudeDelta: 0.05,
    longitudeDelta: 0.05,
  },
};

