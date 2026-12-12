export interface LatLng {
  latitude: number;
  longitude: number;
}

export interface OtpRoute {
  id: string;
  shortName: string;
  longName: string;
  mode: string;
  color?: string;
  agencyName?: string;
}

export interface OtpStop {
  id: string;
  name: string;
  lat: number;
  lon: number;
  code?: string;
}

export interface OtpPattern {
  id: string;
  desc: string;
}

export interface OtpGeometry {
  points: string;
  length: number;
}

export interface OtpPlace {
  name: string;
  lat: number;
  lon: number;
  stopId?: string;
}

export interface OtpLeg {
  startTime: number;
  endTime: number;
  distance: number;
  mode: 'WALK' | 'BUS' | string;
  route?: string;
  routeShortName?: string;
  routeLongName?: string;
  routeColor?: string;
  duration: number;
  from: OtpPlace;
  to: OtpPlace;
  legGeometry: OtpGeometry;
}

export interface OtpItinerary {
  duration: number;
  startTime: number;
  endTime: number;
  walkTime: number;
  transitTime: number;
  waitingTime: number;
  walkDistance: number;
  legs: OtpLeg[];
}

export interface OtpPlanResponse {
  plan?: {
    date: number;
    from: OtpPlace;
    to: OtpPlace;
    itineraries: OtpItinerary[];
  };
  error?: {
    id: number;
    msg: string;
    message: string;
  };
}

export type AppDockMode = 'map' | 'stops';

export interface MapRegion {
  latitude: number;
  longitude: number;
  latitudeDelta: number;
  longitudeDelta: number;
}

