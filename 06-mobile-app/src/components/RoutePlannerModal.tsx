import React, { useState } from 'react';
import {
  StyleSheet,
  View,
  Text,
  TextInput,
  TouchableOpacity,
  ScrollView,
  ActivityIndicator,
  Platform,
} from 'react-native';
import MaterialIcons from '@expo/vector-icons/MaterialIcons';
import { OtpItinerary, LatLng, OtpStop } from '../types/otp.types';
import { formatDuration, formatDistance } from '../utils/polyline';

interface RoutePlannerModalProps {
  visible: boolean;
  origin: { name: string; coord: LatLng };
  destination: { name: string; coord: LatLng } | null;
  stops: OtpStop[];
  itineraries: OtpItinerary[];
  selectedItineraryIndex: number;
  activeItinerary: OtpItinerary | null;
  loading: boolean;
  planMode: 'departAt' | 'arriveBy';
  planTime: string;
  planDate: string;
  isIdealTime: boolean;
  onSetPlanMode: (mode: 'departAt' | 'arriveBy') => void;
  onSetPlanTime: (time: string) => void;
  onSetPlanDate: (date: string) => void;
  onApplyIdealTime: () => void;
  onApplyCurrentTime: () => void;
  onSelectDestinationStop: (stop: OtpStop) => void;
  onSelectOriginStop?: (stop: OtpStop) => void;
  onResetOriginToLocation?: () => void;
  onSwapOriginDestination: () => void;
  onSelectItinerary: (index: number) => void;
  onPlanTrip: () => void;
  onClear: () => void;
  onClose: () => void;
}

export const RoutePlannerModal: React.FC<RoutePlannerModalProps> = ({
  visible,
  origin,
  destination,
  stops,
  itineraries,
  selectedItineraryIndex,
  activeItinerary,
  loading,
  planMode,
  planTime,
  planDate,
  isIdealTime,
  onSetPlanMode,
  onSetPlanTime,
  onSetPlanDate,
  onApplyIdealTime,
  onApplyCurrentTime,
  onSelectDestinationStop,
  onSelectOriginStop,
  onResetOriginToLocation,
  onSwapOriginDestination,
  onSelectItinerary,
  onPlanTrip,
  onClear,
  onClose,
}) => {
  const [destSearchQuery, setDestSearchQuery] = useState('');
  const [isEditingOrigin, setIsEditingOrigin] = useState(false);
  const [originSearchQuery, setOriginSearchQuery] = useState('');
  const [isMinimized, setIsMinimized] = useState(false); // [NEW] Estado de minimização

  React.useEffect(() => {
    if (visible) {
      setIsMinimized(false);
    }
  }, [visible]);

  if (!visible) return null;

  // Filtro de paradas para sugestão rápida de destino
  const filteredStops = destSearchQuery.trim()
    ? stops.filter((s) =>
        s.name.toLowerCase().includes(destSearchQuery.toLowerCase())
      ).slice(0, 8)
    : stops.slice(0, 6);

  // Filtro de paradas para origem (caso esteja editando)
  const filteredOriginStops = originSearchQuery.trim()
    ? stops.filter((s) =>
        s.name.toLowerCase().includes(originSearchQuery.toLowerCase())
      ).slice(0, 8)
    : stops.slice(0, 6);

  return (
    <View style={styles.overlay} pointerEvents="box-none">
      <View style={styles.card}>
        {/* Top Header com Origem e Destino estilo Google Maps */}
        <View style={styles.header}>
          <View style={styles.headerTopBar}>
            <TouchableOpacity
              onPress={onClose}
              style={styles.backBtn}
              accessible={true}
              accessibilityRole="button"
              accessibilityLabel="Voltar ao mapa"
              accessibilityHint="Toque duas vezes para fechar o planejador de rotas"
            >
              <MaterialIcons name="arrow-back" size={24} color="#202124" />
            </TouchableOpacity>

            <Text
              style={styles.headerTitle}
              numberOfLines={1}
              accessible={true}
              accessibilityRole="header"
            >
              {isMinimized && destination ? `${origin.name} → ${destination.name}` : 'Rotas de Transporte'}
            </Text>

            {itineraries.length > 0 && (
              <TouchableOpacity
                onPress={() => setIsMinimized(!isMinimized)}
                style={styles.clearHeaderBtn}
                accessible={true}
                accessibilityRole="button"
                accessibilityLabel={isMinimized ? 'Expandir painel' : 'Minimizar painel'}
              >
                <MaterialIcons name={isMinimized ? 'expand-less' : 'expand-more'} size={24} color="#202124" />
              </TouchableOpacity>
            )}

            {(destination || itineraries.length > 0) && (
              <TouchableOpacity
                onPress={() => {
                  setIsMinimized(false);
                  onClear();
                }}
                style={styles.clearHeaderBtn}
                accessible={true}
                accessibilityRole="button"
                accessibilityLabel="Limpar rota atual"
              >
                <Text style={styles.clearHeaderBtnText}>Limpar</Text>
              </TouchableOpacity>
            )}
          </View>

          {/* Oculta o conteúdo se estiver minimizado */}
          {!isMinimized && (
            <View>
              {/* Inputs de Origem e Destino com botão de Inversão */}
          <View style={styles.inputsWrapper}>
            <View style={styles.dotsColumn}>
              <View style={[styles.indicatorDot, styles.originDot]} />
              <View style={styles.connectorLine} />
              <View style={[styles.indicatorDot, styles.destDot]} />
            </View>

            <View style={styles.fieldsColumn}>
              {/* Campo de Origem */}
              <View style={styles.fieldBox}>
                <MaterialIcons
                  name={
                    origin.name === 'Sua localização'
                      ? 'my-location'
                      : 'trip-origin'
                  }
                  size={16}
                  color="#1a73e8"
                />
                {isEditingOrigin ? (
                  <TextInput
                    style={styles.inputStyle}
                    placeholder="Buscar parada de partida..."
                    placeholderTextColor="#5f6368"
                    value={originSearchQuery}
                    onChangeText={setOriginSearchQuery}
                    autoFocus
                  />
                ) : (
                  <TouchableOpacity
                    style={styles.fieldTouchArea}
                    onPress={() => setIsEditingOrigin(true)}
                    accessible={true}
                    accessibilityRole="button"
                    accessibilityLabel={`Ponto de partida: ${origin.name}. Toque para alterar.`}
                  >
                    <Text style={styles.originText} numberOfLines={1}>
                      {origin.name}
                    </Text>
                  </TouchableOpacity>
                )}

                {origin.name !== 'Sua localização' && onResetOriginToLocation && (
                  <TouchableOpacity
                    onPress={() => {
                      setIsEditingOrigin(false);
                      onResetOriginToLocation();
                    }}
                    style={styles.fieldClearBtn}
                    accessible={true}
                    accessibilityRole="button"
                    accessibilityLabel="Voltar para minha localização"
                  >
                    <MaterialIcons name="my-location" size={16} color="#1a73e8" />
                  </TouchableOpacity>
                )}
              </View>

              {/* Campo de Destino */}
              <View style={[styles.fieldBox, styles.destFieldBox]}>
                <MaterialIcons name="place" size={16} color="#ea4335" />
                {destination ? (
                  <Text
                    style={styles.destText}
                    numberOfLines={1}
                    accessible={true}
                    accessibilityLabel={`Destino selecionado: ${destination.name}`}
                  >
                    {destination.name}
                  </Text>
                ) : (
                  <TextInput
                    style={styles.inputStyle}
                    placeholder="Escolher destino ou parada..."
                    placeholderTextColor="#5f6368"
                    value={destSearchQuery}
                    onChangeText={setDestSearchQuery}
                    accessible={true}
                    accessibilityRole="search"
                    accessibilityLabel="Campo de destino. Digite o nome da parada ou endereço"
                  />
                )}

                {destination && (
                  <TouchableOpacity
                    onPress={() => onSelectDestinationStop(null as any)}
                    style={styles.fieldClearBtn}
                    accessible={true}
                    accessibilityRole="button"
                    accessibilityLabel="Remover destino"
                  >
                    <MaterialIcons name="close" size={18} color="#5f6368" />
                  </TouchableOpacity>
                )}
              </View>
            </View>

            {/* Botão de Inversão Origem <-> Destino */}
            <TouchableOpacity
              style={styles.swapBtn}
              onPress={onSwapOriginDestination}
              disabled={!destination}
              accessible={true}
              accessibilityRole="button"
              accessibilityLabel="Inverter ponto de partida e destino"
              accessibilityHint="Toque duas vezes para trocar a ordem da rota"
            >
              <MaterialIcons
                name="swap-vert"
                size={24}
                color={destination ? '#1a73e8' : '#dadce0'}
              />
            </TouchableOpacity>
          </View>

          {/* Barra Minimalista e Flat de Horário (Partida/Chegada e Horário Ideal) */}
          <View style={styles.scheduleRow}>
            {/* Seletor Partida / Chegada */}
            <View style={styles.modeToggleGroup}>
              <TouchableOpacity
                style={[
                  styles.modeChip,
                  planMode === 'departAt' && styles.modeChipActive,
                ]}
                onPress={() => onSetPlanMode('departAt')}
                accessible={true}
                accessibilityRole="button"
                accessibilityState={{ selected: planMode === 'departAt' }}
                accessibilityLabel="Calcular rota por horário de partida"
              >
                <Text
                  style={[
                    styles.modeChipText,
                    planMode === 'departAt' && styles.modeChipTextActive,
                  ]}
                >
                  Partida
                </Text>
              </TouchableOpacity>

              <TouchableOpacity
                style={[
                  styles.modeChip,
                  planMode === 'arriveBy' && styles.modeChipActive,
                ]}
                onPress={() => onSetPlanMode('arriveBy')}
                accessible={true}
                accessibilityRole="button"
                accessibilityState={{ selected: planMode === 'arriveBy' }}
                accessibilityLabel="Calcular rota por horário de chegada"
              >
                <Text
                  style={[
                    styles.modeChipText,
                    planMode === 'arriveBy' && styles.modeChipTextActive,
                  ]}
                >
                  Chegada
                </Text>
              </TouchableOpacity>
            </View>

            {/* Campo de Horário */}
            <View style={styles.timeInputBox}>
              <MaterialIcons name="schedule" size={14} color="#5f6368" />
              <TextInput
                style={styles.timeTextInput}
                value={planTime}
                onChangeText={onSetPlanTime}
                placeholder="11:30"
                placeholderTextColor="#80868b"
                keyboardType="numbers-and-punctuation"
                maxLength={5}
                accessible={true}
                accessibilityLabel={`Horário de ${
                  planMode === 'departAt' ? 'partida' : 'chegada'
                }: ${planTime}`}
              />
            </View>

            {/* Botão Flat Minimalista: Horário Ideal */}
            <TouchableOpacity
              style={[
                styles.idealChip,
                isIdealTime && styles.idealChipActive,
              ]}
              onPress={onApplyIdealTime}
              accessible={true}
              accessibilityRole="button"
              accessibilityLabel="Horário ideal: Dia útil às 11:30 com linhas ativas"
              accessibilityHint="Toque para simular rota com todas as linhas de ônibus ativas"
            >
              <MaterialIcons
                name="bolt"
                size={15}
                color={isIdealTime ? '#1a73e8' : '#5f6368'}
              />
              <Text
                style={[
                  styles.idealChipText,
                  isIdealTime && styles.idealChipTextActive,
                ]}
              >
                Horário ideal
              </Text>
            </TouchableOpacity>

            {/* Botão Agora */}
            <TouchableOpacity
              style={[styles.nowChip, !isIdealTime && styles.nowChipActive]}
              onPress={onApplyCurrentTime}
              accessible={true}
              accessibilityRole="button"
              accessibilityLabel="Usar horário atual"
            >
              <Text
                style={[
                  styles.nowChipText,
                  !isIdealTime && styles.nowChipTextActive,
                ]}
              >
                Agora
              </Text>
            </TouchableOpacity>
          </View>
            </View>
          )}
        </View>

        {/* Sugestões de Origem (quando editando a origem) */}
        {!isMinimized && isEditingOrigin && (
          <ScrollView
            style={styles.suggestionsScroll}
            keyboardShouldPersistTaps="handled"
          >
            <Text style={styles.suggestionsTitle}>
              Selecione a parada de partida:
            </Text>
            {filteredOriginStops.map((stop) => (
              <TouchableOpacity
                key={`origin-suggestion-${stop.id}`}
                style={styles.suggestionRow}
                onPress={() => {
                  if (onSelectOriginStop) onSelectOriginStop(stop);
                  setIsEditingOrigin(false);
                  setOriginSearchQuery('');
                }}
                accessible={true}
                accessibilityRole="button"
                accessibilityLabel={`Definir partida: ${stop.name}`}
              >
                <View style={styles.suggestionIcon}>
                  <MaterialIcons
                    name="directions-bus"
                    size={18}
                    color="#1a73e8"
                  />
                </View>
                <Text style={styles.suggestionText} numberOfLines={1}>
                  {stop.name}
                </Text>
              </TouchableOpacity>
            ))}
          </ScrollView>
        )}

        {/* Lista de Sugestões de Destino Rápidas (quando nenhum destino foi fixado) */}
        {!isMinimized && !destination && !isEditingOrigin && (
          <ScrollView
            style={styles.suggestionsScroll}
            keyboardShouldPersistTaps="handled"
          >
            <Text style={styles.suggestionsTitle}>
              Selecione uma parada como destino:
            </Text>
            {filteredStops.map((stop) => (
              <TouchableOpacity
                key={`dest-suggestion-${stop.id}`}
                style={styles.suggestionRow}
                onPress={() => {
                  setDestSearchQuery('');
                  onSelectDestinationStop(stop);
                }}
                accessible={true}
                accessibilityRole="button"
                accessibilityLabel={`Definir destino: ${stop.name}`}
              >
                <View style={styles.suggestionIcon}>
                  <MaterialIcons
                    name="directions-bus"
                    size={18}
                    color="#5f6368"
                  />
                </View>
                <Text style={styles.suggestionText} numberOfLines={1}>
                  {stop.name}
                </Text>
              </TouchableOpacity>
            ))}
          </ScrollView>
        )}

        {/* Botão de Calcular Rota (quando o destino está selecionado e ainda não calculou) */}
        {!isMinimized && destination && itineraries.length === 0 && !isEditingOrigin && (
          <View style={styles.planActionArea}>
            <TouchableOpacity
              style={[styles.calcButton, loading && styles.calcButtonDisabled]}
              onPress={onPlanTrip}
              disabled={loading}
              accessible={true}
              accessibilityRole="button"
              accessibilityLabel="Calcular trajeto de transporte público"
              accessibilityHint="Toque para traçar os trechos de ônibus e caminhada pelo OpenTripPlanner"
            >
              {loading ? (
                <ActivityIndicator size="small" color="#ffffff" />
              ) : (
                <>
                  <MaterialIcons name="directions" size={20} color="#ffffff" />
                  <Text style={styles.calcButtonText}>
                    Calcular Trajeto ({isIdealTime ? 'Horário Ideal' : planTime})
                  </Text>
                </>
              )}
            </TouchableOpacity>
          </View>
        )}

        {/* Seletor de Opções Alternativas de Itinerário (estilo Google Maps) */}
        {!isMinimized && itineraries.length > 1 && (
          <View style={styles.optionsSelectorArea}>
            <ScrollView
              horizontal
              showsHorizontalScrollIndicator={false}
              contentContainerStyle={styles.optionsScrollContent}
            >
              {itineraries.slice(0, 4).map((itin, idx) => {
                const busLegs = itin.legs.filter((l) => l.mode === 'BUS');
                const isSelected = selectedItineraryIndex === idx;

                return (
                  <TouchableOpacity
                    key={`itin-option-${idx}`}
                    style={[
                      styles.optionCard,
                      isSelected && styles.optionCardSelected,
                    ]}
                    onPress={() => onSelectItinerary(idx)}
                    accessible={true}
                    accessibilityRole="button"
                    accessibilityState={{ selected: isSelected }}
                    accessibilityLabel={`Opção ${idx + 1}: ${formatDuration(
                      itin.duration
                    )}, ${
                      busLegs.length > 0
                        ? `com linha ${busLegs.map((b) => b.routeShortName).join(', ')}`
                        : 'a pé'
                    }`}
                  >
                    <View style={styles.optionBadgesRow}>
                      {busLegs.length > 0 ? (
                        busLegs.map((b, bIdx) => (
                          <View
                            key={bIdx}
                            style={[
                              styles.smallRouteBadge,
                              {
                                backgroundColor: b.routeColor
                                  ? `#${b.routeColor}`
                                  : '#1a73e8',
                              },
                            ]}
                          >
                            <Text style={styles.smallRouteBadgeText}>
                              {b.routeShortName || 'BUS'}
                            </Text>
                          </View>
                        ))
                      ) : (
                        <MaterialIcons
                          name="directions-walk"
                          size={18}
                          color="#7f8c8d"
                        />
                      )}
                      <Text
                        style={[
                          styles.optionDurationText,
                          isSelected && styles.optionDurationTextSelected,
                        ]}
                      >
                        {formatDuration(itin.duration)}
                      </Text>
                    </View>
                  </TouchableOpacity>
                );
              })}
            </ScrollView>
          </View>
        )}

        {/* Resumo do Itinerário Ativo */}
        {!isMinimized && activeItinerary && (
          <ScrollView
            style={styles.itineraryScroll}
            contentContainerStyle={styles.itineraryContent}
          >
            <View
              style={styles.summaryBar}
              accessible={true}
              accessibilityRole="summary"
              accessibilityLabel={`Tempo total de viagem: ${formatDuration(
                activeItinerary.duration
              )}. Caminhada de ${formatDuration(
                activeItinerary.walkTime
              )} e transporte coletivo de ${formatDuration(
                activeItinerary.transitTime
              )}.`}
            >
              <View style={styles.summaryHeaderRow}>
                <Text style={styles.summaryDuration}>
                  {formatDuration(activeItinerary.duration)}
                </Text>
                <View style={styles.badgeTransit}>
                  <MaterialIcons
                    name="directions-bus"
                    size={16}
                    color="#1e8e3e"
                  />
                  <Text style={styles.badgeTransitText}>
                    {activeItinerary.legs.some((l) => l.mode === 'BUS')
                      ? 'Ônibus disponível'
                      : 'A pé'}
                  </Text>
                </View>
              </View>

              <Text style={styles.summarySubtitle}>
                A pé: {formatDuration(activeItinerary.walkTime)} (
                {formatDistance(activeItinerary.walkDistance)}) • Ônibus:{' '}
                {formatDuration(activeItinerary.transitTime)}
              </Text>
            </View>

            {/* Trechos Passo a Passo */}
            <View style={styles.legsList}>
              {activeItinerary.legs.map((leg, idx) => {
                const isWalk = leg.mode === 'WALK';
                const legColor = isWalk
                  ? '#7f8c8d'
                  : leg.routeColor
                  ? `#${leg.routeColor}`
                  : '#1a73e8';

                return (
                  <View
                    key={idx}
                    style={styles.legItem}
                    accessible={true}
                    accessibilityRole="text"
                    accessibilityLabel={
                      isWalk
                        ? `Passo ${idx + 1}: Caminhar ${formatDistance(
                            leg.distance
                          )}, tempo estimado de ${formatDuration(leg.duration)}`
                        : `Passo ${idx + 1}: Embarcar no ônibus da linha ${
                            leg.routeShortName || leg.route
                          } até ${leg.to.name}, tempo de ${formatDuration(
                            leg.duration
                          )}`
                    }
                  >
                    <View style={styles.legIconCol}>
                      <View
                        style={[styles.legBadge, { backgroundColor: legColor }]}
                      >
                        <MaterialIcons
                          name={isWalk ? 'directions-walk' : 'directions-bus'}
                          size={16}
                          color="#ffffff"
                        />
                      </View>
                      {idx < activeItinerary.legs.length - 1 && (
                        <View style={styles.legTrack} />
                      )}
                    </View>

                    <View style={styles.legDetailCol}>
                      <Text style={styles.legTitle}>
                        {isWalk
                          ? `Caminhar até ${leg.to?.name || 'parada de embarque'}`
                          : `Linha ${leg.routeShortName || ''} - ${
                              leg.routeLongName || 'Ônibus'
                            }`}
                      </Text>
                      <Text style={styles.legMeta}>
                        {formatDuration(leg.duration)} •{' '}
                        {formatDistance(leg.distance)}
                      </Text>
                    </View>
                  </View>
                );
              })}
            </View>
          </ScrollView>
        )}
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  overlay: {
    position: 'absolute',
    left: 16,
    right: 16,
    bottom: Platform.OS === 'ios' ? 96 : 84,
    maxHeight: '82%',
    zIndex: 14,
  },
  card: {
    backgroundColor: '#ffffff',
    borderRadius: 20,
    elevation: 8,
    shadowColor: '#000000',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.25,
    shadowRadius: 8,
    overflow: 'hidden',
  },
  header: {
    padding: 14,
    backgroundColor: '#f8f9fa',
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: '#dadce0',
  },
  headerTopBar: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 10,
  },
  backBtn: {
    padding: 4,
    marginRight: 10,
  },
  headerTitle: {
    fontSize: 16,
    fontWeight: '700',
    color: '#202124',
    flex: 1,
  },
  clearHeaderBtn: {
    paddingVertical: 4,
    paddingHorizontal: 8,
  },
  clearHeaderBtnText: {
    color: '#1a73e8',
    fontWeight: '600',
    fontSize: 13,
  },
  inputsWrapper: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  dotsColumn: {
    alignItems: 'center',
    marginRight: 10,
    width: 14,
  },
  indicatorDot: {
    width: 10,
    height: 10,
    borderRadius: 5,
  },
  originDot: {
    backgroundColor: '#1a73e8',
  },
  destDot: {
    backgroundColor: '#ea4335',
  },
  connectorLine: {
    width: 2,
    height: 22,
    backgroundColor: '#bdc1c6',
    marginVertical: 4,
  },
  fieldsColumn: {
    flex: 1,
    gap: 8,
  },
  fieldBox: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#ffffff',
    borderWidth: 1,
    borderColor: '#dadce0',
    borderRadius: 8,
    paddingHorizontal: 10,
    height: 38,
    gap: 8,
  },
  destFieldBox: {
    borderColor: '#e8eaed',
  },
  fieldTouchArea: {
    flex: 1,
  },
  originText: {
    fontSize: 13,
    fontWeight: '600',
    color: '#1a73e8',
  },
  destText: {
    fontSize: 13,
    fontWeight: '600',
    color: '#202124',
    flex: 1,
  },
  inputStyle: {
    fontSize: 13,
    color: '#202124',
    flex: 1,
    paddingVertical: 0,
  },
  fieldClearBtn: {
    padding: 4,
  },
  swapBtn: {
    padding: 8,
    marginLeft: 6,
    borderRadius: 20,
  },
  scheduleRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginTop: 10,
    paddingTop: 8,
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: '#e8eaed',
    gap: 6,
  },
  modeToggleGroup: {
    flexDirection: 'row',
    backgroundColor: '#e8eaed',
    borderRadius: 14,
    padding: 2,
  },
  modeChip: {
    paddingVertical: 4,
    paddingHorizontal: 8,
    borderRadius: 12,
  },
  modeChipActive: {
    backgroundColor: '#ffffff',
    elevation: 1,
  },
  modeChipText: {
    fontSize: 11,
    color: '#5f6368',
    fontWeight: '500',
  },
  modeChipTextActive: {
    color: '#202124',
    fontWeight: '700',
  },
  timeInputBox: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#ffffff',
    borderWidth: 1,
    borderColor: '#dadce0',
    borderRadius: 14,
    paddingHorizontal: 8,
    height: 28,
    gap: 4,
  },
  timeTextInput: {
    fontSize: 12,
    color: '#202124',
    fontWeight: '600',
    paddingVertical: 0,
    minWidth: 38,
  },
  idealChip: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#ffffff',
    borderWidth: 1,
    borderColor: '#dadce0',
    paddingVertical: 4,
    paddingHorizontal: 8,
    borderRadius: 14,
    gap: 4,
  },
  idealChipActive: {
    backgroundColor: '#e8f0fe',
    borderColor: '#1a73e8',
  },
  idealChipText: {
    fontSize: 11,
    color: '#5f6368',
    fontWeight: '500',
  },
  idealChipTextActive: {
    color: '#1a73e8',
    fontWeight: '700',
  },
  nowChip: {
    paddingVertical: 4,
    paddingHorizontal: 8,
    borderRadius: 14,
    backgroundColor: '#ffffff',
    borderWidth: 1,
    borderColor: '#dadce0',
  },
  nowChipActive: {
    backgroundColor: '#e8f0fe',
    borderColor: '#1a73e8',
  },
  nowChipText: {
    fontSize: 11,
    color: '#5f6368',
    fontWeight: '500',
  },
  nowChipTextActive: {
    color: '#1a73e8',
    fontWeight: '700',
  },
  suggestionsScroll: {
    maxHeight: 180,
    paddingHorizontal: 16,
    paddingTop: 10,
  },
  suggestionsTitle: {
    fontSize: 12,
    fontWeight: '600',
    color: '#5f6368',
    marginBottom: 8,
    textTransform: 'uppercase',
  },
  suggestionRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 10,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: '#f1f3f4',
  },
  suggestionIcon: {
    marginRight: 10,
  },
  suggestionText: {
    fontSize: 13,
    color: '#202124',
    flex: 1,
  },
  planActionArea: {
    padding: 14,
  },
  calcButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#1a73e8',
    paddingVertical: 12,
    borderRadius: 24,
    gap: 8,
    elevation: 3,
  },
  calcButtonDisabled: {
    backgroundColor: '#bdc1c6',
  },
  calcButtonText: {
    color: '#ffffff',
    fontSize: 14,
    fontWeight: '700',
  },
  optionsSelectorArea: {
    paddingHorizontal: 14,
    paddingTop: 10,
    paddingBottom: 4,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: '#dadce0',
  },
  optionsScrollContent: {
    gap: 8,
  },
  optionCard: {
    backgroundColor: '#f1f3f4',
    paddingVertical: 6,
    paddingHorizontal: 12,
    borderRadius: 16,
    borderWidth: 1.5,
    borderColor: 'transparent',
  },
  optionCardSelected: {
    backgroundColor: '#e8f0fe',
    borderColor: '#1a73e8',
  },
  optionBadgesRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  smallRouteBadge: {
    paddingHorizontal: 6,
    paddingVertical: 2,
    borderRadius: 4,
  },
  smallRouteBadgeText: {
    color: '#ffffff',
    fontSize: 11,
    fontWeight: '700',
  },
  optionDurationText: {
    fontSize: 13,
    fontWeight: '600',
    color: '#3c4043',
  },
  optionDurationTextSelected: {
    color: '#1a73e8',
    fontWeight: '700',
  },
  itineraryScroll: {
    maxHeight: 230,
  },
  itineraryContent: {
    padding: 14,
  },
  summaryBar: {
    backgroundColor: '#f1f8e9',
    padding: 12,
    borderRadius: 10,
    marginBottom: 14,
  },
  summaryHeaderRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  summaryDuration: {
    fontSize: 22,
    fontWeight: '800',
    color: '#1e8e3e',
  },
  badgeTransit: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#e8f5e9',
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 12,
    gap: 4,
  },
  badgeTransitText: {
    fontSize: 12,
    fontWeight: '700',
    color: '#1e8e3e',
  },
  summarySubtitle: {
    fontSize: 12,
    color: '#5f6368',
    marginTop: 4,
  },
  legsList: {
    paddingLeft: 4,
  },
  legItem: {
    flexDirection: 'row',
    marginBottom: 12,
  },
  legIconCol: {
    alignItems: 'center',
    marginRight: 12,
    width: 28,
  },
  legBadge: {
    width: 28,
    height: 28,
    borderRadius: 14,
    alignItems: 'center',
    justifyContent: 'center',
  },
  legTrack: {
    width: 2,
    flex: 1,
    backgroundColor: '#dadce0',
    marginTop: 4,
  },
  legDetailCol: {
    flex: 1,
    justifyContent: 'center',
  },
  legTitle: {
    fontSize: 13,
    fontWeight: '600',
    color: '#202124',
  },
  legMeta: {
    fontSize: 12,
    color: '#5f6368',
    marginTop: 2,
  },
});
