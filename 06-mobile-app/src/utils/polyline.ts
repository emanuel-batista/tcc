import { LatLng } from '../types/otp.types';

/**
 * Decodifica uma string de polilinha codificada no formato do Google Maps / OpenTripPlanner
 * @param encoded Polilinha codificada
 * @param precision Fator de precisão (padrão 5, 1e-5)
 * @returns Array de coordenadas { latitude, longitude }
 */
export function decodePolyline(encoded: string, precision: number = 5): LatLng[] {
  if (!encoded) return [];

  const points: LatLng[] = [];
  let index = 0;
  const len = encoded.length;
  let lat = 0;
  let lng = 0;
  const factor = Math.pow(10, precision);

  while (index < len) {
    let b: number;
    let shift = 0;
    let result = 0;

    do {
      b = encoded.charCodeAt(index++) - 63;
      result |= (b & 0x1f) << shift;
      shift += 5;
    } while (b >= 0x20);

    const dlat = (result & 1) !== 0 ? ~(result >> 1) : result >> 1;
    lat += dlat;

    shift = 0;
    result = 0;

    do {
      b = encoded.charCodeAt(index++) - 63;
      result |= (b & 0x1f) << shift;
      shift += 5;
    } while (b >= 0x20);

    const dlng = (result & 1) !== 0 ? ~(result >> 1) : result >> 1;
    lng += dlng;

    points.push({
      latitude: lat / factor,
      longitude: lng / factor,
    });
  }

  return points;
}

/**
 * Formata segundos em formato legível (ex: "18 min" ou "1 h 12 min")
 */
export function formatDuration(seconds: number): string {
  if (!seconds || seconds <= 0) return '0 min';
  const mins = Math.round(seconds / 60);
  if (mins < 60) return `${mins} min`;
  const hours = Math.floor(mins / 60);
  const remainingMins = mins % 60;
  return remainingMins > 0 ? `${hours} h ${remainingMins} min` : `${hours} h`;
}

/**
 * Formata metros em km ou m (ex: "450 m" ou "2.3 km")
 */
export function formatDistance(meters: number): string {
  if (!meters || meters <= 0) return '0 m';
  if (meters < 1000) return `${Math.round(meters)} m`;
  return `${(meters / 1000).toFixed(1)} km`;
}

