(function () {
  'use strict';
  angular.module('hz').controller('DestinationCtrl', function ($scope, $http) {
    $http.get('http://localhost:8000/freezer_ui/api/clients').
        success(function(data, status, headers, config) {
            $scope.clients = data
        });
    });
}());
