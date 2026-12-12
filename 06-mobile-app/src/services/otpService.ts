import { ENV } from '../config/env';
import {
  OtpRoute,
  OtpStop,
  OtpPattern,
  OtpGeometry,
  OtpPlanResponse,
} from '../types/otp.types';

class OtpService {
  private baseUrl: string;

  constructor() {
    this.baseUrl = ENV.OTP_API_URL;
  }

  private async fetchJson<T>(endpoint: string, timeoutMs = 8000): Promise<T> {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const response = await fetch(`${this.baseUrl}${endpoint}`, {
        signal: controller.signal,
        headers: {
          Accept: 'application/json',
        },
      });

      if (!response.ok) {
        throw new Error(`OTP HTTP Error: ${response.status} ${response.statusText}`);
      }

      return (await response.json()) as T;
    } finally {
      clearTimeout(timeoutId);
    }
  }

  /**
   * Busca todas as linhas de ônibus disponíveis no GTFS indexado
   */
  async getRoutes(): Promise<OtpRoute[]> {
    try {
      const routes = await this.fetchJson<OtpRoute[]>('/otp/routers/default/index/routes');
      return Array.isArray(routes) ? routes : [];
    } catch (error) {
      console.warn('Erro ao buscar linhas do OTP:', error);
      return [];
    }
  }

  /**
   * Busca todas as paradas de ônibus cadastradas no sistema
   */
  async getStops(): Promise<OtpStop[]> {
    try {
      const stops = await this.fetchJson<OtpStop[]>('/otp/routers/default/index/stops');
      return Array.isArray(stops) ? stops : [];
    } catch (error) {
      console.warn('Erro ao buscar paradas do OTP:', error);
      return [];
    }
  }

  /**
   * Busca os padrões de percurso (ida / volta) de uma linha
   */
  async getRoutePatterns(routeId: string): Promise<OtpPattern[]> {
    try {
      const patterns = await this.fetchJson<OtpPattern[]>(
        `/otp/routers/default/index/routes/${encodeURIComponent(routeId)}/patterns`
      );
      return Array.isArray(patterns) ? patterns : [];
    } catch (error) {
      console.warn(`Erro ao buscar patterns da linha ${routeId}:`, error);
      return [];
    }
  }

  /**
   * Busca a geometria da polilinha para um padrão de percurso específico
   */
  async getPatternGeometry(patternId: string): Promise<OtpGeometry | null> {
    try {
      return await this.fetchJson<OtpGeometry>(
        `/otp/routers/default/index/patterns/${encodeURIComponent(patternId)}/geometry`
      );
    } catch (error) {
      console.warn(`Erro ao buscar geometria do pattern ${patternId}:`, error);
      return null;
    }
  }

  /**
   * Busca as paradas pertencentes a uma linha
   */
  async getRouteStops(routeId: string): Promise<OtpStop[]> {
    try {
      const stops = await this.fetchJson<OtpStop[]>(
        `/otp/routers/default/index/routes/${encodeURIComponent(routeId)}/stops`
      );
      return Array.isArray(stops) ? stops : [];
    } catch (error) {
      console.warn(`Erro ao buscar paradas da rota ${routeId}:`, error);
      return [];
    }
  }

  /**
   * Planeja uma rota multimodal (ônibus + caminhada) entre dois pontos
   */
  async planTrip(
    fromLat: number,
    fromLon: number,
    toLat: number,
    toLon: number,
    options?: { date?: string; time?: string; mode?: string; arriveBy?: boolean }
  ): Promise<OtpPlanResponse | null> {
    try {
      const mode = options?.mode || 'TRANSIT,WALK';
      let endpoint = `/otp/routers/default/plan?fromPlace=${fromLat},${fromLon}&toPlace=${toLat},${toLon}&mode=${mode}`;

      // PRIORIZAÇÃO DE PONTO MAIS PRÓXIMO: desencoraja fortemente caminhadas longas (walkReluctance)
      // e reduz a penalidade por esperar no ponto (waitReluctance), priorizando distância sobre horário.
      endpoint += '&walkReluctance=20&waitReluctance=0.1&maxWalkDistance=1200&transferPenalty=0';

      if (options?.date) {
        endpoint += `&date=${encodeURIComponent(options.date)}`;
      }
      if (options?.time) {
        endpoint += `&time=${encodeURIComponent(options.time)}`;
      }
      if (options?.arriveBy) {
        endpoint += `&arriveBy=true`;
      }

      return await this.fetchJson<OtpPlanResponse>(endpoint, 12000);
    } catch (error) {
      console.warn('Erro ao planejar rota no OTP:', error);
      return null;
    }
  }
}

export const otpService = new OtpService();

