import React, { useState, useEffect } from 'react';
import { Box, VStack, Heading, Text, Badge, Icon, Fade, SimpleGrid, FormControl, FormLabel, Select } from '@chakra-ui/react';
import { useUserProfile } from '../context/UserProfileContext';
import { FaFingerprint } from 'react-icons/fa';

export const ControlSimulator = () => {
  const { profile, updateProfile } = useUserProfile() as any;
  const [isClient, setIsClient] = useState(false);

  useEffect(() => { setIsClient(true); }, []);

  // GROUND TRUTH: Hardcoded data for the 'Wonderful' storyline
  const STORY = {
    anon: {
      l1: "DATA", l2: "INVISIBILITY", l3: "PROTOCOL",
      desc: "If you are not part of the data, you are overlooked. Systems are making decisions about your future of work without your input. Use your voice to regain agency."
    },
    guest: {
      l1: "STRUCTURAL", l2: "ALIGNMENT", l3: "INITIATED",
      desc: `Calibration for ${profile?.job || 'Node'} in ${profile?.industry || 'Sector'} is active. Displacement modeling live.`
    }
  };

  if (!isClient) return <Box minH="60vh" bg="black" />;

  const isGuest = !!(profile?.industry && profile.industry !== '');
  const tier = isGuest ? 'guest' : 'anon';

  return (
    <VStack spacing={12} w="full" py={10} px={6}>
      {/* SELECTION NODE */}
      <SimpleGrid columns={[1, null, 2]} spacing={6} w="full" maxW="900px" p={8} bg="rgba(255,255,255,0.02)" border="1px solid" borderColor="whiteAlpha.100" borderRadius="4px">
        <FormControl>
          <FormLabel fontSize="10px" fontWeight="900" color="whiteAlpha.400" letterSpacing="2px">INDUSTRY SUBSTRATE</FormLabel>
          <Select placeholder="Identify Industry" value={profile?.industry} onChange={(e) => updateProfile({ industry: e.target.value })} h="60px" bg="black" borderRadius="4px">
            <option value="Finance">Finance & Banking</option>
            <option value="Tech">Technology & SaaS</option>
            <option value="Healthcare">Healthcare & Pharma</option>
            <option value="Manufacturing">Manufacturing & Logistics</option>
          </Select>
        </FormControl>
        <FormControl>
          <FormLabel fontSize="10px" fontWeight="900" color="whiteAlpha.400" letterSpacing="2px">PROFESSIONAL NODE</FormLabel>
          <Select placeholder="Identify Role" value={profile?.job} onChange={(e) => updateProfile({ job: e.target.value })} h="60px" bg="black" borderRadius="4px">
            <option value="Executive">Executive / Leadership</option>
            <option value="Manager">Management / Operations</option>
            <option value="Engineer">Engineering / Technical</option>
          </Select>
        </FormControl>
      </SimpleGrid>

      <Fade in={isClient}>
        <VStack spacing={8} textAlign="center">
          {tier === 'anon' && <Icon as={FaFingerprint} boxSize={16} color="#FF007A" mb={4} />}
          <Heading className="font-burst" sx={{ fontSize: '72px', fontWeight: '900', lineHeight: '0.9' }}>
            {STORY[tier].l1}<br />
            <span style={{ color: tier === 'anon' ? '#4A5568' : '#00F2FF' }}>{STORY[tier].l2}</span> <span style={{ color: '#FF007A' }}>{STORY[tier].l3}</span>
          </Heading>
          <VStack p={tier === 'anon' ? 12 : 0} bg={tier === 'anon' ? 'rgba(255,0,122,0.05)' : 'transparent'} border={tier === 'anon' ? '1px solid #FF007A33' : 'none'} borderRadius="4px" maxW="3xl" spacing={6}>
             {tier === 'anon' && <Badge colorScheme="red" variant="solid" px={4} py={1}>SIGNAL LOST: INVISIBLE NODE</Badge>}
             <Text fontSize="2xl" color="whiteAlpha.800" lineHeight="1.4">
               {STORY[tier].desc}
             </Text>
             {tier === 'anon' && (
               <Text mt={4} color="#00F2FF" fontWeight="900" letterSpacing="3px" fontSize="sm">SELECT AN INDUSTRY ABOVE TO INITIALIZE YOUR NODE.</Text>
             )}
          </VStack>
        </VStack>
      </Fade>
    </VStack>
  );
};