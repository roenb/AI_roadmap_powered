import React, { useState, useRef } from 'react';
import { 
  Box, Input, List, ListItem, InputGroup, InputRightElement, 
  Icon, useOutsideClick, Text 
} from '@chakra-ui/react';
import { FaChevronDown, FaSearch, FaPen } from 'react-icons/fa';

interface TypeSelectProps {
  options?: string[]; // Made optional
  placeholder: string;
  value: string;
  onChange: (val: string) => void;
  label: string;
}

export const TypeSelect = ({ options = [], placeholder, value, onChange, label }: TypeSelectProps) => {
  const [isOpen, setIsOpen] = useState(false);
  const [filter, setFilter] = useState('');
  const wrapperRef = useRef(null);

  useOutsideClick({
    ref: wrapperRef,
    handler: () => setIsOpen(false),
  });

  // [FIX] Safety check for undefined options
  const safeOptions = Array.isArray(options) ? options : [];

  const filteredOptions = safeOptions.filter(opt => 
    opt.toLowerCase().includes(filter.toLowerCase())
  );

  const handleSelect = (val: string) => {
    onChange(val);
    setFilter(val);
    setIsOpen(false);
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value;
    setFilter(val);
    onChange(val);
    setIsOpen(true);
  };

  return (
    <Box w="full" ref={wrapperRef} position="relative">
        <Text fontSize="xs" color="cyan.400" mb={1} textTransform="uppercase" letterSpacing="wider">{label}</Text>
        <InputGroup>
            <Input 
                placeholder={placeholder}
                value={filter || value}
                onChange={handleChange}
                onFocus={() => setIsOpen(true)}
                bg="blackAlpha.600"
                borderColor={isOpen ? "cyan.400" : "gray.700"}
                color="white"
                _focus={{ borderColor: "cyan.400", boxShadow: "0 0 10px rgba(0,240,255,0.2)" }}
            />
            <InputRightElement>
                <Icon as={isOpen ? FaSearch : FaChevronDown} color="gray.500" fontSize="xs" />
            </InputRightElement>
        </InputGroup>

        {isOpen && (
            <List 
                position="absolute" 
                top="100%" 
                left={0} 
                right={0} 
                mt={1} 
                bg="#0A1020" 
                border="1px solid" 
                borderColor="gray.700" 
                borderRadius="md" 
                maxH="200px" 
                overflowY="auto" 
                zIndex={1000}
                boxShadow="dark-lg"
            >
                {filter && !safeOptions.includes(filter) && (
                    <ListItem 
                        px={4} py={2} 
                        fontSize="sm" 
                        color="pink.300" 
                        borderBottom="1px solid" 
                        borderColor="whiteAlpha.100"
                        cursor="default"
                    >
                        <Icon as={FaPen} mr={2} size="xs" />
                        Use custom: "{filter}"
                    </ListItem>
                )}

                {filteredOptions.length > 0 ? filteredOptions.map((opt) => (
                    <ListItem 
                        key={opt} 
                        px={4} 
                        py={2} 
                        cursor="pointer" 
                        _hover={{ bg: "cyan.900", color: "white" }} 
                        color="gray.300"
                        fontSize="sm"
                        onClick={() => handleSelect(opt)}
                    >
                        {opt}
                    </ListItem>
                )) : (
                    <ListItem px={4} py={2} fontSize="xs" color="gray.500">
                        No standard matches. Type to create.
                    </ListItem>
                )}
            </List>
        )}
    </Box>
  );
};