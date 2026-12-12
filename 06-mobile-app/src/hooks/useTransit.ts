import { useState, useEffect, useCallback, useMemo } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import {
  AppDockMode,
  OtpRoute,
  OtpStop,
  OtpItinerary,
  LatLng,
  MapRegion,
} from '../types/otp.types';
import { ENV } from '../config/env';
import { otpService } from '../services/otpService';
import { decodePolyline } from '../utils/polyline';

export interface ItineraryLegDisplay {
  points: LatLng[];
  mode: string;
  color: string;
}

// Limiar de zoom seguro: abaixo de 0.035 (~zoom 14+), os pontos de ônibus aparecem
export const ZOOM_THRESHOLD_LAT_DELTA = 0.035;

/**
 * Retorna a data de hoje ou próximo dia útil no formato MM-DD-YYYY
 */
export function getIdealDateFormatted(): string {
  const now = new Date();
  const day = now.getDay();
  // Se for sábado (6) ou domingo (0), avança para segunda-feira
  if (day === 0 || day === 6) {
    const daysUntilMon = day === 0 ? 1 : 2;
    const nextMon = new Date(now);
    nextMon.setDate(now.getDate() + daysUntilMon);
    const mm = String(nextMon.getMonth() + 1).padStart(2, '0');
    const dd = String(nextMon.getDate()).padStart(2, '0');
    const yyyy = nextMon.getFullYear();
    return `${mm}-${dd}-${yyyy}`;
  }
  // Dia de semana (segunda a sexta): usa a data de hoje
  const mm = String(now.getMonth() + 1).padStart(2, '0');
  const dd = String(now.getDate()).padStart(2, '0');
  const yyyy = now.getFullYear();
  return `${mm}-${dd}-${yyyy}`;
}

/**
 * Retorna a data de hoje no formato MM-DD-YYYY
 */
export function getTodayFormatted(): string {
  const now = new Date();
  const mm = String(now.getMonth() + 1).padStart(2, '0');
  const dd = String(now.getDate()).padStart(2, '0');
  const yyyy = now.getFullYear();
  return `${mm}-${dd}-${yyyy}`;
}

/**
 * Retorna o horário atual no formato HH:mm
 */
export function getCurrentTimeFormatted(): string {
  const now = new Date();
  const hh = String(now.getHours()).padStart(2, '0');
  const min = String(now.getMinutes()).padStart(2, '0');
  return `${hh}:${min}`;
}

export function useTransit() {
  // Modo da barra inferior ('map' | 'stops')
  const [dockMode, setDockMode] = useState<AppDockMode>('map');

  // Região atual e localização do usuário
  const [currentRegion, setCurrentRegion] = useState<MapRegion>(ENV.MAP_INITIAL_REGION);
  const [userLocation, setUserLocation] = useState<LatLng>({
    latitude: ENV.MAP_INITIAL_REGION.latitude,
    longitude: ENV.MAP_INITIAL_REGION.longitude,
  });

  // Dados carregados do OTP
  const [routes, setRoutes] = useState<OtpRoute[]>([]);
  const [stops, setStops] = useState<OtpStop[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Barra de Pesquisa
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [isSearchOpen, setIsSearchOpen] = useState<boolean>(false);

  // Linha Selecionada
  const [selectedRoute, setSelectedRoute] = useState<OtpRoute | null>(null);
  const [selectedRouteCoordinates, setSelectedRouteCoordinates] = useState<LatLng[]>([]);
  const [selectedRouteStops, setSelectedRouteStops] = useState<OtpStop[]>([]);

  // Parada Selecionada
  const [selectedStop, setSelectedStop] = useState<OtpStop | null>(null);

  // Planejador de Rotas
  const [origin, setOrigin] = useState<{ name: string; coord: LatLng }>({
    name: 'Sua localização',
    coord: {
      latitude: ENV.MAP_INITIAL_REGION.latitude,
      longitude: ENV.MAP_INITIAL_REGION.longitude,
    },
  });
  const [destination, setDestination] = useState<{ name: string; coord: LatLng } | null>(null);
  const [isPlannerOpen, setIsPlannerOpen] = useState<boolean>(false);
  const [planningLoading, setPlanningLoading] = useState<boolean>(false);

  // Todos os itinerários retornados pelo OTP e o selecionado
  const [itineraries, setItineraries] = useState<OtpItinerary[]>([]);
  const [selectedItineraryIndex, setSelectedItineraryIndex] = useState<number>(0);
  const [activeItinerary, setActiveItinerary] = useState<OtpItinerary | null>(null);
  const [itineraryLegs, setItineraryLegs] = useState<ItineraryLegDisplay[]>([]);

  // Configurações de Horário de Viagem
  // Padrão: Horário Ideal (11:30) em dia útil
  const [planMode, setPlanMode] = useState<'departAt' | 'arriveBy'>('departAt');
  const [planTime, setPlanTime] = useState<string>('11:30');
  const [planDate, setPlanDate] = useState<string>(getIdealDateFormatted());
  const [isIdealTime, setIsIdealTime] = useState<boolean>(true);

  // Carrega rotas e paradas na inicialização
  useEffect(() => {
    let isMounted = true;

    async function loadInitialData() {
      setLoading(true);
      try {
        // Busca as rotas sempre do servidor
        const routesPromise = otpService.getRoutes();
        
        // Tenta carregar as paradas do cache local
        let fetchedStops: OtpStop[] = [];
        try {
          const cachedStopsStr = await AsyncStorage.getItem('@araraquara_stops_cache');
          if (cachedStopsStr) {
            fetchedStops = JSON.parse(cachedStopsStr);
            console.log(`[Cache] Carregou ${fetchedStops.length} paradas locais.`);
          }
        } catch (e) {
          console.warn('Erro ao ler cache de paradas:', e);
        }
        
        // Se não tinha no cache, busca do servidor
        if (fetchedStops.length === 0) {
          fetchedStops = await otpService.getStops();
          if (fetchedStops.length > 0) {
            try {
              await AsyncStorage.setItem('@araraquara_stops_cache', JSON.stringify(fetchedStops));
              console.log(`[Cache] Salvou ${fetchedStops.length} paradas no dispositivo.`);
            } catch (e) {
              console.warn('Erro ao salvar cache de paradas:', e);
            }
          }
        }

        const fetchedRoutes = await routesPromise;

        if (isMounted) {
          setRoutes(fetchedRoutes);
          setStops(fetchedStops);
        }
      } catch (err) {
        if (isMounted) {
          setErrorMsg('Não foi possível conectar ao servidor OTP.');
        }
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    }

    loadInitialData();

    return () => {
      isMounted = false;
    };
  }, []);

  // Atualização da localização do usuário a partir do GPS do MapView
  const handleUserLocationChange = useCallback((coord: LatLng) => {
    setUserLocation(coord);
    setOrigin((prev) => {
      if (prev.name === 'Sua localização') {
        return { name: 'Sua localização', coord };
      }
      return prev;
    });
  }, []);

  // Atualização da região da câmera do mapa
  const handleRegionChangeComplete = useCallback((region: MapRegion) => {
    setCurrentRegion(region);
  }, []);

  // Verifica se o zoom atual é suficiente para mostrar paradas
  const isZoomSufficient = useMemo(() => {
    return currentRegion.latitudeDelta <= ZOOM_THRESHOLD_LAT_DELTA;
  }, [currentRegion.latitudeDelta]);

  // Filtro espacial (Bounding Box) de paradas na tela
  const visibleStops = useMemo(() => {
    if (dockMode !== 'stops' || !isZoomSufficient) {
      return [];
    }

    const latMin = currentRegion.latitude - currentRegion.latitudeDelta / 2;
    const latMax = currentRegion.latitude + currentRegion.latitudeDelta / 2;
    const lonMin = currentRegion.longitude - currentRegion.longitudeDelta / 2;
    const lonMax = currentRegion.longitude + currentRegion.longitudeDelta / 2;

    const filtered: OtpStop[] = [];
    for (let i = 0; i < stops.length; i++) {
      const s = stops[i];
      if (
        s.lat >= latMin &&
        s.lat <= latMax &&
        s.lon >= lonMin &&
        s.lon <= lonMax
      ) {
        filtered.push(s);
        if (filtered.length >= 60) break;
      }
    }

    return filtered;
  }, [dockMode, isZoomSufficient, stops, currentRegion]);

  // Resultados filtrados da busca
  const searchResults = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) {
      return {
        routes: routes.slice(0, 10),
        stops: stops.slice(0, 10),
      };
    }

    const filteredRoutes = routes.filter(
      (r) =>
        r.shortName?.toLowerCase().includes(q) ||
        r.longName?.toLowerCase().includes(q)
    );

    const filteredStops = stops.filter((s) =>
      s.name?.toLowerCase().includes(q)
    );

    return {
      routes: filteredRoutes.slice(0, 20),
      stops: filteredStops.slice(0, 20),
    };
  }, [searchQuery, routes, stops]);

  // Selecionar uma linha para exibir trajeto
  const handleSelectRoute = useCallback(async (route: OtpRoute) => {
    setSelectedRoute(route);
    setIsSearchOpen(false);
    setSearchQuery('');
    setActiveItinerary(null);
    setItineraries([]);
    setItineraryLegs([]);

    try {
      const [patterns, routeStops] = await Promise.all([
        otpService.getRoutePatterns(route.id),
        otpService.getRouteStops(route.id),
      ]);

      setSelectedRouteStops(routeStops);

      if (patterns.length > 0) {
        const geometry = await otpService.getPatternGeometry(patterns[0].id);
        if (geometry?.points) {
          const coords = decodePolyline(geometry.points);
          setSelectedRouteCoordinates(coords);
        } else {
          setSelectedRouteCoordinates([]);
        }
      } else {
        setSelectedRouteCoordinates([]);
      }
    } catch (err) {
      console.warn('Erro ao carregar detalhes da rota:', err);
    }
  }, []);

  // Limpar seleção de linha
  const handleClearRoute = useCallback(() => {
    setSelectedRoute(null);
    setSelectedRouteCoordinates([]);
    setSelectedRouteStops([]);
  }, []);

  // Selecionar parada
  const handleSelectStop = useCallback((stop: OtpStop) => {
    setSelectedStop(stop);
  }, []);

  // Limpar parada
  const handleClearStop = useCallback(() => {
    setSelectedStop(null);
  }, []);

  // Inverter origem e destino
  const handleSwapOriginDestination = useCallback(() => {
    if (!destination) return;
    const oldOrigin = origin;
    const oldDest = destination;
    setOrigin(oldDest);
    setDestination(oldOrigin);
  }, [origin, destination]);

  // Aplica o Horário Ideal rápido
  const applyIdealTime = useCallback(() => {
    const idealDate = getIdealDateFormatted();
    setPlanMode('departAt');
    setPlanTime('11:30');
    setPlanDate(idealDate);
    setIsIdealTime(true);
  }, []);

  // Aplica o Horário Atual (Agora)
  const applyCurrentTime = useCallback(() => {
    const nowTime = getCurrentTimeFormatted();
    const today = getTodayFormatted();
    setPlanMode('departAt');
    setPlanTime(nowTime);
    setPlanDate(today);
    setIsIdealTime(false);
  }, []);

  // Selecionar entre as opções alternativas de itinerário
  const handleSelectItinerary = useCallback(
    (index: number) => {
      setSelectedItineraryIndex(index);
      const itin = itineraries[index];
      if (itin) {
        setActiveItinerary(itin);
        const legs: ItineraryLegDisplay[] = itin.legs.map((leg) => {
          const points = decodePolyline(leg.legGeometry?.points || '');
          const isWalk = leg.mode === 'WALK';
          const color = isWalk
            ? '#7f8c8d'
            : leg.routeColor
            ? `#${leg.routeColor}`
            : '#1a73e8';
          return { points, mode: leg.mode, color };
        });
        setItineraryLegs(legs);
      }
    },
    [itineraries]
  );

  // Planejar rota entre origem e destino com priorização de ÔNIBUS
  const handlePlanTrip = useCallback(async () => {
    if (!origin || !destination) return;

    setPlanningLoading(true);
    setErrorMsg(null);

    try {
      const planRes = await otpService.planTrip(
        origin.coord.latitude,
        origin.coord.longitude,
        destination.coord.latitude,
        destination.coord.longitude,
        {
          date: planDate,
          time: planTime,
          arriveBy: planMode === 'arriveBy',
        }
      );

      const rawItins = planRes?.plan?.itineraries;
      if (rawItins && rawItins.length > 0) {
        // PRIORIZAÇÃO CRÍTICA:
        // O OTP retorna itinerários de caminhada pura (WALK) e de transporte (BUS).
        // Ordenamos para que os itinerários com ÔNIBUS fiquem sempre no topo!
        const sortedItins = [...rawItins].sort((a, b) => {
          const aHasBus = a.legs.some((l) => l.mode === 'BUS');
          const bHasBus = b.legs.some((l) => l.mode === 'BUS');
          if (aHasBus && !bHasBus) return -1;
          if (!aHasBus && bHasBus) return 1;
          return a.duration - b.duration;
        });

        setItineraries(sortedItins);
        setSelectedItineraryIndex(0);

        const bestItin = sortedItins[0];
        setActiveItinerary(bestItin);

        const legs: ItineraryLegDisplay[] = bestItin.legs.map((leg) => {
          const points = decodePolyline(leg.legGeometry?.points || '');
          const isWalk = leg.mode === 'WALK';
          const color = isWalk
            ? '#7f8c8d'
            : leg.routeColor
            ? `#${leg.routeColor}`
            : '#1a73e8';
          return {
            points,
            mode: leg.mode,
            color,
          };
        });

        setItineraryLegs(legs);
      } else {
        setErrorMsg(
          'Nenhum trajeto de transporte encontrado para o horário selecionado.'
        );
      }
    } catch (err) {
      setErrorMsg('Falha ao planejar trajeto.');
    } finally {
      setPlanningLoading(false);
    }
  }, [origin, destination, planDate, planTime, planMode]);

  // Limpar planejamento
  const handleClearPlan = useCallback(() => {
    setDestination(null);
    setItineraries([]);
    setActiveItinerary(null);
    setItineraryLegs([]);
    setIsPlannerOpen(false);
  }, []);

  return {
    dockMode,
    setDockMode,
    currentRegion,
    userLocation,
    isZoomSufficient,
    visibleStops,
    routes,
    stops,
    loading,
    errorMsg,
    searchQuery,
    setSearchQuery,
    isSearchOpen,
    setIsSearchOpen,
    searchResults,
    selectedRoute,
    selectedRouteCoordinates,
    selectedRouteStops,
    selectedStop,
    origin,
    setOrigin,
    destination,
    setDestination,
    isPlannerOpen,
    setIsPlannerOpen,
    planningLoading,
    itineraries,
    selectedItineraryIndex,
    activeItinerary,
    itineraryLegs,
    planMode,
    setPlanMode,
    planTime,
    setPlanTime,
    planDate,
    setPlanDate,
    isIdealTime,
    applyIdealTime,
    applyCurrentTime,
    handleUserLocationChange,
    handleRegionChangeComplete,
    handleSelectRoute,
    handleClearRoute,
    handleSelectStop,
    handleClearStop,
    handleSwapOriginDestination,
    handleSelectItinerary,
    handlePlanTrip,
    handleClearPlan,
  };
}
