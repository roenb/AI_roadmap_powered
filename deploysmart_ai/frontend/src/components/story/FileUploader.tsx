import React, { useCallback } from 'react';
import { Box, VStack, Text, Icon } from '@chakra-ui/react';
import { useDropzone } from 'react-dropzone';

interface FileUploaderProps {
  onUpload: (file: File) => void;
}

export const FileUploader: React.FC<FileUploaderProps> = ({ onUpload }) => {
  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length > 0) {
      onUpload(acceptedFiles[0]);
    }
  }, [onUpload]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/zip': ['.zip'],
      'application/x-zip-compressed': ['.zip']
    },
    multiple: false
  });

  const activeBg = "rgba(0, 242, 255, 0.05)";
  const borderColor = isDragActive ? "#00F2FF" : "whiteAlpha.300";

  return (
    <Box
      {...getRootProps()}
      p={10}
      border="2px dashed"
      borderColor={borderColor}
      borderRadius="4px"
      bg={isDragActive ? activeBg : "transparent"}
      cursor="pointer"
      transition="all 0.2s"
      _hover={{ borderColor: "#FF007A", bg: "rgba(255, 0, 122, 0.02)" }}
      textAlign="center"
    >
      <input {...getInputProps()} />
      <VStack spacing={4}>
        <Icon viewBox="0 0 24 24" boxSize={10} color={isDragActive ? "#00F2FF" : "whiteAlpha.600"}>
          <path
            fill="currentColor"
            d="M19.35 10.04C18.67 6.59 15.64 4 12 4 9.11 4 6.6 5.64 5.35 8.04 2.34 8.36 0 10.91 0 14c0 3.31 2.69 6 6 6h13c2.76 0 5-2.24 5-5 0-2.64-2.05-4.78-4.65-4.96zM14 13v4h-4v-4H7l5-5 5 5h-3z"
          />
        </Icon>
        <VStack spacing={1}>
          <Text fontWeight="bold" color="white">{isDragActive ? "DROP ARCHIVE" : "UPLOAD LINKEDIN ZIP"}</Text>
          <Text fontSize="xs" color="whiteAlpha.500">Drag & drop or click to authorize ingestion</Text>
        </VStack>
      </VStack>
    </Box>
  );
};