import React, { useState, useEffect } from 'react';
import {
  Modal, ModalOverlay, ModalContent, Box, Text, Progress, VStack, useToast,
  Button, HStack, List, ListItem, ListIcon, Badge, Icon, Link
} from '@chakra-ui/react';
import { useUserProfile } from '../context/UserProfileContext';
import { FileUploader } from './FileUploader';
import { FaCheckCircle, FaExternalLinkAlt, FaLock, FaGlobeAmericas, FaEuroSign, FaDatabase } from 'react-icons/fa';

export const DataLiberationModal = ({ isOpen, onClose }: any) => {
  const [view, setView] = useState<'select' | 'upload' | 'processing'>('select');
  const [logs, setLogs] = useState<string[]>([]);
  const [isEUHint, setIsEUHint] = useState(false);
  const { synthesizeAccount } = useUserProfile() as any;
  const toast = useToast();

  useEffect(() => {
    const tz = Intl.DateTimeFormat().resolvedOptions().timeZone;
    if (tz.includes('Europe')) setIsEUHint(true);
  }, []);

  const handleUpload = async (file: File) => {
    setView('processing');
    const addLog = (msg: string) => setLogs(prev => [...prev.slice(-3), `${new Date().toLocaleTimeString()} > ${msg}`]);
    try {
      addLog("Initiating Neural Ingestion...");
      const formData = new FormData();
      formData.append('file', file);
      const response = await fetch(`http://localhost:8000/analyze/history`, { 
        method: 'POST', 
        body: formData, 
        mode: 'cors'
      });
      if (!response.ok) throw new Error(`Backend Error: ${response.status}`);
      const result = await response.json();
      await synthesizeAccount(result.data || result);
      toast({ title: "NODE SECURED", status: "success" });
      setTimeout(onClose, 1000);
    } catch (err: any) {
      addLog(`ERROR: ${err.message}`);
      toast({ title: "INGESTION FAILED", description: "Verify Backend Route Alignment", status: "error" });
      setTimeout(() => setView('upload'), 3000);
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} size="xl" isCentered>
      <ModalOverlay backdropFilter="blur(15px)" bg="rgba(0,0,0,0.85)" />
      <ModalContent bg="#050505" border="1px solid #FF007A" p={8} borderRadius="4px">
        <VStack spacing={6} align="stretch">
          <HStack justify="space-between">
            <HStack color="#FF007A"><Icon as={FaDatabase} /><Text className="font-burst" fontSize="lg" letterSpacing="2px">IDENTITY LIBERATION</Text></HStack>
            {isEUHint && <Badge colorScheme="cyan" fontSize="xs">EU REGION DETECTED</Badge>}
          </HStack>

          {view === 'select' && (
            <VStack spacing={6} align="stretch">
              <Text color="whiteAlpha.800" fontSize="sm">Select your regional access protocol:</Text>
              <Button variant="outline" colorScheme="cyan" h="90px" justifyContent="flex-start" px={6} onClick={() => toast({title: "GDPR API Nudge", status: "info"})} borderWidth={isEUHint ? "2px" : "1px"}>
                <HStack spacing={4}><Icon as={FaEuroSign} boxSize={6} /><VStack align="start" spacing={0}><Text fontWeight="bold">EU / EEA / SWITZERLAND</Text><Text fontSize="10px" opacity={0.7}>Direct Portability API</Text></VStack></HStack>
              </Button>
              <Button variant="outline" colorScheme="pink" h="90px" justifyContent="flex-start" px={6} onClick={() => setView('upload')} borderWidth={!isEUHint ? "2px" : "1px"}>
                <HStack spacing={4}><Icon as={FaGlobeAmericas} boxSize={6} /><VStack align="start" spacing={0}><Text fontWeight="bold">GLOBAL / NON-EU</Text><Text fontSize="10px" opacity={0.7}>Manual Archive Ingestion</Text></VStack></HStack>
              </Button>
            </VStack>
          )}

          {view === 'upload' && (
            <VStack spacing={6} align="stretch">
              <Box bg="whiteAlpha.50" p={5} borderLeft="4px solid #FF007A">
                <Text fontSize="xs" color="whiteAlpha.900" mb={2} fontWeight="bold">MANUAL ARCHIVE REQUIRED</Text>
                <Text fontSize="10px" color="whiteAlpha.600" lineHeight="1.5">
                  LinkedIn API is restricted outside the EU. Request your 'Member Data' from LinkedIn. Note: A 24-hour verification window applies.
                </Text>
                <Link href="https://www.linkedin.com/psettings/member-data" isExternal color="cyan.400" fontSize="10px" mt={3} display="flex" alignItems="center">
                  Open LinkedIn Settings <Icon as={FaExternalLinkAlt} ml={1} />
                </Link>
              </Box>
              <FileUploader onUpload={handleUpload} />
              <Button size="xs" variant="ghost" color="whiteAlpha.400" onClick={() => setView('select')}>Back</Button>
            </VStack>
          )}

          {view === 'processing' && (
            <VStack spacing={6} py={10}>
              <Progress w="full" size="xs" isIndeterminate colorScheme="pink" />
              <Box w="full" bg="black" p={4} border="1px solid" borderColor="whiteAlpha.200">
                {logs.map((log, i) => (<Text key={i} fontSize="10px" fontFamily="mono" color="cyan.400">{log}</Text>))}
              </Box>
            </VStack>
          )}
        </VStack>
      </ModalContent>
    </Modal>
  );
};