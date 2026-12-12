import React, { useRef, useEffect, useState } from 'react';
import {
  StyleSheet,
  View,
  Text,
  StatusBar,
  SafeAreaView,
  TouchableOpacity,
  Platform,
  PermissionsAndroid,
} from 'react-native';
import MapView, { PROVIDER_GOOGLE, Polyline, Marker } from 'react-native-maps';
import MaterialIcons from '@expo/vector-icons/MaterialIcons';

import { ENV } from './src/config/env';
import { useTransit } from './src/hooks/useTransit';
import { HeaderSearchBar } from './src/components/HeaderSearchBar';
import { BottomDock } from './src/components/BottomDock';
import { SearchResultsModal } from './src/components/SearchResultsModal';
import { LineDetailCard } from './src/components/LineDetailCard';
import { StopDetailCard } from './src/components/StopDetailCard';
import { RoutePlannerModal } from './src/components/RoutePlannerModal';
import { CustomMarker } from './src/components/CustomMarker';
import { OtpStop, LatLng } from './src/types/otp.types';

export default function App() {
  const mapRef = useRef<MapView | null>(null);
  const [hasLocationPermission, setHasLocationPermission] = useState<boolean>(false);

  // Solicitar permissão de GPS em tempo de execução no Android
  useEffect(() => {
    async function requestLocationPermission() {
      if (Platform.OS === 'android') {
        try {
          const granted = await PermissionsAndroid.request(
            PermissionsAndroid.PERMISSIONS.ACCESS_FINE_LOCATION,
            {
              title: 'Permissão de Localização',
              message:
                'O aplicativo precisa da sua localização para mostrar sua posição no mapa e planejar rotas de ônibus a partir de onde você está.',
              buttonNeutral: 'Depois',
              buttonNegative: 'Cancelar',
              buttonPositive: 'Permitir',
            }
          );
          setHasLocationPermission(granted === PermissionsAndroid.RESULTS.GRANTED);
        } catch (err) {
          console.warn('Erro ao solicitar permissão de GPS:', err);
        }
      } else {
        setHasLocationPermission(true);
      }
    }

    requestLocationPermission();
  }, []);

  const {
    dockMode,
    setDockMode,
    userLocation,
    isZoomSufficient,
    visibleStops,
    stops,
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
  } = useTransit();

  // Ajusta a câmera do mapa quando a linha selecionada tiver coordenadas
  useEffect(() => {
    if (selectedRouteCoordinates.length > 1 && mapRef.current) {
      mapRef.current.fitToCoordinates(selectedRouteCoordinates, {
        edgePadding: { top: 120, right: 60, bottom: 200, left: 60 },
        animated: true,
      });
    }
  }, [selectedRouteCoordinates]);

  // Ajusta a câmera quando uma rota é calculada
  useEffect(() => {
    if (activeItinerary && itineraryLegs.length > 0 && mapRef.current) {
      const allPoints = itineraryLegs.flatMap((leg) => leg.points);
      if (allPoints.length > 1) {
        mapRef.current.fitToCoordinates(allPoints, {
          edgePadding: { top: 140, right: 60, bottom: 260, left: 60 },
          animated: true,
        });
      }
    }
  }, [activeItinerary, itineraryLegs]);

  // Centralizar na localização do usuário
  const handleRecenterUser = () => {
    if (mapRef.current && userLocation) {
      mapRef.current.animateToRegion(
        {
          latitude: userLocation.latitude,
          longitude: userLocation.longitude,
          latitudeDelta: 0.02,
          longitudeDelta: 0.02,
        },
        500
      );
    }
  };

  // Definir origem a partir do card da parada
  const handleSetOriginFromStop = (stop: OtpStop) => {
    setOrigin({
      name: stop.name,
      coord: { latitude: stop.lat, longitude: stop.lon },
    });
    handleClearStop();
    setIsPlannerOpen(true);
  };

  // Definir destino a partir do card da parada
  const handleSetDestinationFromStop = (stop: OtpStop) => {
    setDestination({
      name: stop.name,
      coord: { latitude: stop.lat, longitude: stop.lon },
    });
    handleClearStop();
    setIsPlannerOpen(true);
  };

  // Selecionar parada como destino dentro do modal de rotas
  const handleSelectDestinationFromPlanner = (stop: OtpStop) => {
    if (!stop) {
      setDestination(null);
      return;
    }
    setDestination({
      name: stop.name,
      coord: { latitude: stop.lat, longitude: stop.lon },
    });
  };

  // Toque longo no mapa para fixar destino diretamente
  const handleMapLongPress = (coord: LatLng) => {
    setDestination({
      name: 'Local no mapa',
      coord,
    });
    setIsPlannerOpen(true);
  };

  // Centraliza o mapa ao escolher uma parada na busca superior
  const handleSelectStopFromSearch = (stop: OtpStop) => {
    setIsSearchOpen(false);
    handleSelectStop(stop);
    if (mapRef.current) {
      mapRef.current.animateToRegion(
        {
          latitude: stop.lat,
          longitude: stop.lon,
          latitudeDelta: 0.015,
          longitudeDelta: 0.015,
        },
        600
      );
    }
  };

  return (
    <SafeAreaView style={styles.safeArea} accessible={false}>
      <StatusBar
        barStyle="dark-content"
        backgroundColor="transparent"
        translucent
      />

      <View style={styles.container}>
        {/* Mapa Principal */}
        <MapView
          ref={mapRef}
          provider={PROVIDER_GOOGLE}
          style={styles.map}
          initialRegion={ENV.MAP_INITIAL_REGION}
          showsUserLocation={true}
          showsMyLocationButton={false}
          showsCompass={false}
          toolbarEnabled={false}
          onUserLocationChange={(e) => {
            const coord = e.nativeEvent.coordinate;
            if (coord) {
              handleUserLocationChange({
                latitude: coord.latitude,
                longitude: coord.longitude,
              });
            }
          }}
          onRegionChangeComplete={handleRegionChangeComplete}
          onLongPress={(e) => handleMapLongPress(e.nativeEvent.coordinate)}
          onPress={() => {
            if (selectedStop) handleClearStop();
          }}
          accessible={true}
          accessibilityLabel="Mapa de Araraquara"
          accessibilityHint="Toque e segure em qualquer ponto do mapa para definir um destino de rota"
        >
          {/* Polilinha do Trajeto da Linha Selecionada */}
          {selectedRouteCoordinates.length > 0 && (
            <Polyline
              coordinates={selectedRouteCoordinates}
              strokeColor={
                selectedRoute?.color ? `#${selectedRoute.color}` : '#1a73e8'
              }
              strokeWidth={5}
              lineJoin="round"
              lineCap="round"
            />
          )}

          {/* Polilinhas dos Trechos do Itinerário de Rota Planejada */}
          {itineraryLegs.map((leg, idx) => (
            <Polyline
              key={`leg-poly-${idx}`}
              coordinates={leg.points}
              strokeColor={leg.color}
              strokeWidth={leg.mode === 'WALK' ? 4 : 6}
              lineDashPattern={leg.mode === 'WALK' ? [4, 4] : undefined}
            />
          ))}

          {/* Marcador de Origem (Planejador) */}
          {origin && (
            <Marker
              coordinate={origin.coord}
              title="Origem"
              description={origin.name}
              pinColor="#1a73e8"
            />
          )}

          {/* Marcador de Destino (Planejador) */}
          {destination && (
            <Marker
              coordinate={destination.coord}
              title="Destino"
              description={destination.name}
              pinColor="#ea4335"
            />
          )}

          {/* Marcadores das Paradas da Linha Selecionada */}
          {selectedRouteStops.map((stop) => (
            <CustomMarker
              key={`route-stop-${stop.id}`}
              stop={stop}
              isSelected={selectedStop?.id === stop.id}
              onPress={handleSelectStop}
            />
          ))}

          {/* Marcadores de Paradas Otimizados (apenas na área visível com zoom adequado) */}
          {dockMode === 'stops' &&
            selectedRouteStops.length === 0 &&
            visibleStops.map((stop) => (
              <CustomMarker
                key={`all-stop-${stop.id}`}
                stop={stop}
                isSelected={selectedStop?.id === stop.id}
                onPress={handleSelectStop}
              />
            ))}
        </MapView>

        {/* Barra de Pesquisa Flutuante Superior com botão de Rotas */}
        <HeaderSearchBar
          value={searchQuery}
          onChangeText={(text) => {
            setSearchQuery(text);
            if (!isSearchOpen) setIsSearchOpen(true);
          }}
          onFocus={() => setIsSearchOpen(true)}
          onClear={() => {
            setSearchQuery('');
            setIsSearchOpen(false);
          }}
          onOpenDirections={() => setIsPlannerOpen(true)}
          isSearching={isSearchOpen}
        />

        {/* Aviso de Zoom Discreto para Paradas (otimização de desempenho) */}
        {dockMode === 'stops' && !isZoomSufficient && (
          <View
            style={styles.zoomHintPill}
            accessible={true}
            accessibilityRole="alert"
            accessibilityLabel="Aproxime o zoom no mapa para visualizar as paradas de ônibus nesta região"
          >
            <MaterialIcons name="zoom-in" size={18} color="#1a73e8" />
            <Text style={styles.zoomHintText}>
              Aproxime o zoom para ver as paradas
            </Text>
          </View>
        )}

        {/* Notificação Discreta de Erro ou Horário do OTP */}
        {errorMsg && (
          <View
            style={styles.errorToast}
            accessible={true}
            accessibilityRole="alert"
            accessibilityLabel={errorMsg}
          >
            <MaterialIcons name="info-outline" size={18} color="#c5221f" />
            <Text style={styles.errorToastText}>{errorMsg}</Text>
          </View>
        )}

        {/* Botão Flutuante de Minha Localização (GPS) */}
        {!isSearchOpen && !isPlannerOpen && (
          <TouchableOpacity
            style={styles.locationButton}
            onPress={handleRecenterUser}
            accessible={true}
            accessibilityRole="button"
            accessibilityLabel="Centralizar na minha localização"
            accessibilityHint="Toque duas vezes para mover o mapa para a sua posição atual"
          >
            <MaterialIcons name="my-location" size={22} color="#1a73e8" />
          </TouchableOpacity>
        )}

        {/* Modal com Resultados da Busca */}
        <SearchResultsModal
          visible={isSearchOpen}
          routes={searchResults.routes}
          stops={searchResults.stops}
          onSelectRoute={handleSelectRoute}
          onSelectStop={handleSelectStopFromSearch}
          onClose={() => setIsSearchOpen(false)}
        />

        {/* Card Inferior: Detalhes da Linha Ativa */}
        {selectedRoute && !isSearchOpen && (
          <LineDetailCard
            route={selectedRoute}
            stopsCount={selectedRouteStops.length}
            onClose={handleClearRoute}
          />
        )}

        {/* Card Inferior: Detalhes da Parada Clicada */}
        {selectedStop && !selectedRoute && !isPlannerOpen && (
          <StopDetailCard
            stop={selectedStop}
            onSetOrigin={handleSetOriginFromStop}
            onSetDestination={handleSetDestinationFromStop}
            onClose={handleClearStop}
          />
        )}

        {/* Painel Inferior: Planejador de Rotas Intuitivo */}
        <RoutePlannerModal
          visible={isPlannerOpen}
          origin={origin}
          destination={destination}
          stops={stops}
          itineraries={itineraries}
          selectedItineraryIndex={selectedItineraryIndex}
          activeItinerary={activeItinerary}
          loading={planningLoading}
          planMode={planMode}
          planTime={planTime}
          planDate={planDate}
          isIdealTime={isIdealTime}
          onSetPlanMode={setPlanMode}
          onSetPlanTime={setPlanTime}
          onSetPlanDate={setPlanDate}
          onApplyIdealTime={applyIdealTime}
          onApplyCurrentTime={applyCurrentTime}
          onSelectDestinationStop={handleSelectDestinationFromPlanner}
          onSelectOriginStop={handleSetOriginFromStop}
          onResetOriginToLocation={() =>
            setOrigin({ name: 'Sua localização', coord: userLocation })
          }
          onSwapOriginDestination={handleSwapOriginDestination}
          onSelectItinerary={handleSelectItinerary}
          onPlanTrip={handlePlanTrip}
          onClear={handleClearPlan}
          onClose={() => setIsPlannerOpen(false)}
        />

        {/* Dock Flutuante Inferior (Tabs: Mapa / Paradas) */}
        {!isSearchOpen && !isPlannerOpen && (
          <BottomDock
            mode={dockMode}
            onSelectMode={(mode) => setDockMode(mode)}
          />
        )}
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: '#ffffff',
  },
  container: {
    flex: 1,
    position: 'relative',
  },
  map: {
    width: '100%',
    height: '100%',
  },
  zoomHintPill: {
    position: 'absolute',
    top: Platform.OS === 'ios' ? 116 : 106,
    alignSelf: 'center',
    backgroundColor: '#ffffff',
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 20,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    elevation: 4,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.15,
    shadowRadius: 4,
    zIndex: 9,
  },
  zoomHintText: {
    fontSize: 12,
    fontWeight: '600',
    color: '#3c4043',
  },
  errorToast: {
    position: 'absolute',
    top: Platform.OS === 'ios' ? 154 : 144,
    left: 20,
    right: 20,
    backgroundColor: '#fce8e6',
    borderRadius: 12,
    paddingHorizontal: 14,
    paddingVertical: 10,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    zIndex: 9,
    elevation: 3,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.15,
    shadowRadius: 3,
  },
  errorToastText: {
    color: '#c5221f',
    fontSize: 13,
    fontWeight: '500',
    flex: 1,
  },
  locationButton: {
    position: 'absolute',
    bottom: Platform.OS === 'ios' ? 110 : 96,
    right: 18,
    backgroundColor: '#ffffff',
    width: 48,
    height: 48,
    borderRadius: 24,
    alignItems: 'center',
    justifyContent: 'center',
    elevation: 5,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.25,
    shadowRadius: 4,
    zIndex: 10,
  },
});
