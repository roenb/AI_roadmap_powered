import React from "react";
import {
  Box,
  Flex,
  Button,
  useDisclosure,
  Modal,
  ModalOverlay,
  ModalContent,
  ModalHeader,
  ModalBody,
} from "@chakra-ui/react";
import { FaLinkedin } from "react-icons/fa";

const Header: React.FC = () => {
  const { isOpen, onOpen, onClose } = useDisclosure();

  return (
    <Box
      position="sticky"
      top={0}
      zIndex={1000}
      bg="white"
      borderBottom="1px solid"
      borderColor="gray.200"
      py={4}
    >
      <Flex maxW="6xl" mx="auto" px={4} justify="space-between" align="center">
        <Box fontWeight="bold" fontSize="xl">
          Future Smart Job
        </Box>
        <Button
          leftIcon={<FaLinkedin />}
          colorScheme="linkedin"
          onClick={onOpen}
        >
          Login to Unlock
        </Button>
      </Flex>

      <Modal isOpen={isOpen} onClose={onClose} isCentered>
        <ModalOverlay />
        <ModalContent>
          <ModalHeader>LinkedIn Authentication</ModalHeader>
          <ModalBody pb={6}>
            <Button
              w="full"
              colorScheme="linkedin"
              onClick={() => console.log("Auth Triggered")}
            >
              Sign in with LinkedIn
            </Button>
          </ModalBody>
        </ModalContent>
      </Modal>
    </Box>
  );
};

export default Header;
