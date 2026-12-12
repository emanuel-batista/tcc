import React from 'react';
import {
  StyleSheet,
  View,
  TextInput,
  TouchableOpacity,
  Platform,
} from 'react-native';
import MaterialIcons from '@expo/vector-icons/MaterialIcons';

interface HeaderSearchBarProps {
  value: string;
  onChangeText: (text: string) => void;
  onFocus: () => void;
  onClear: () => void;
  onOpenDirections: () => void;
  isSearching: boolean;
}

export const HeaderSearchBar: React.FC<HeaderSearchBarProps> = ({
  value,
  onChangeText,
  onFocus,
  onClear,
  onOpenDirections,
  isSearching,
}) => {
  return (
    <View style={styles.container}>
      <View style={styles.searchBar}>
        {isSearching ? (
          <TouchableOpacity
            accessible={true}
            accessibilityRole="button"
            accessibilityLabel="Voltar ou fechar busca"
            accessibilityHint="Toque duas vezes para fechar o painel de busca"
            onPress={onClear}
            style={styles.actionButton}
          >
            <MaterialIcons name="arrow-back" size={24} color="#5f6368" />
          </TouchableOpacity>
        ) : (
          <TouchableOpacity
            accessible={true}
            accessibilityRole="button"
            accessibilityLabel="Buscar"
            accessibilityHint="Toque para pesquisar linhas ou paradas"
            onPress={onFocus}
            style={styles.actionButton}
          >
            <MaterialIcons name="search" size={24} color="#5f6368" />
          </TouchableOpacity>
        )}

        <TextInput
          style={styles.input}
          placeholder="Pesquisar"
          placeholderTextColor="#5f6368"
          value={value}
          onChangeText={onChangeText}
          onFocus={onFocus}
          returnKeyType="search"
          accessible={true}
          accessibilityRole="search"
          accessibilityLabel="Campo de pesquisa. Digite o nome da linha ou do ponto de ônibus"
          accessibilityHint="Digite o código da linha como VP12 ou o nome da rua"
        />

        {value.length > 0 ? (
          <TouchableOpacity
            accessible={true}
            accessibilityRole="button"
            accessibilityLabel="Limpar texto digitado"
            accessibilityHint="Toque duas vezes para limpar a busca"
            onPress={onClear}
            style={styles.actionButton}
          >
            <MaterialIcons name="close" size={22} color="#5f6368" />
          </TouchableOpacity>
        ) : (
          <TouchableOpacity
            accessible={true}
            accessibilityRole="button"
            accessibilityLabel="Rotas e Como Chegar"
            accessibilityHint="Toque para abrir o planejador de rotas de transporte público"
            onPress={onOpenDirections}
            style={styles.directionsButton}
          >
            <MaterialIcons name="directions" size={20} color="#ffffff" />
          </TouchableOpacity>
        )}
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    position: 'absolute',
    top: Platform.OS === 'ios' ? 54 : 44,
    left: 16,
    right: 16,
    zIndex: 10,
  },
  searchBar: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#ffffff',
    borderRadius: 30,
    height: 52,
    paddingHorizontal: 12,
    elevation: 4,
    shadowColor: '#000000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.15,
    shadowRadius: 6,
  },
  input: {
    flex: 1,
    fontSize: 16,
    color: '#202124',
    paddingVertical: 0,
    paddingHorizontal: 8,
  },
  actionButton: {
    padding: 6,
    justifyContent: 'center',
    alignItems: 'center',
  },
  directionsButton: {
    backgroundColor: '#1a73e8',
    width: 36,
    height: 36,
    borderRadius: 18,
    alignItems: 'center',
    justifyContent: 'center',
    elevation: 2,
    shadowColor: '#1a73e8',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.3,
    shadowRadius: 2,
  },
});
